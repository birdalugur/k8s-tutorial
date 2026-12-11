# Uygulamalı Proje: Web Uygulaması + MongoDB

Şimdiye kadar öğrendiğimiz her şeyi birleştirme zamanı. İki videoda neredeyse aynı mimaride iki uygulamalı proje var; tekrara düşmemek için onları tek bir projede birleştirdik:

- **Bölüm A**: Nana'nın **mongo-express + MongoDB** kurulumu, minikube'da adım adım, çalıştırılabilir hâlde.
- **Bölüm B**: Anton'un "team directory" uygulamasının **production'a daha yakın iyileştirmeleri** (namespace, kalıcı depolama, Recreate stratejisi, readiness probe, ConfigMap'ten `envFrom`) ve **dayanıklılık testleri** (ölçekleme, pod silme, veritabanını durdurma).

<!--TOC-->

## Mimari

![Proje bileşenleri: MongoDB pod'u ve internal service'i; DB URL'sini tutan ConfigMap; DB kullanıcı adı ve parolasını tutan Secret; ortam değişkenleriyle yapılandırılan Mongo Express Deployment'ı. Toplam: 2 Deployment/Pod, 2 Service, 1 ConfigMap, 1 Secret.](../assets/frames/v4-proje-bilesenleri.jpg "Kaynak: Video 4 — TechWorld with Nana, “Kubernetes Tutorial for Beginners”, 1:17:30")

![Proje mimarisi: tarayıcı → external service → mongo-express → internal service → MongoDB](../assets/diagrams/proje-mimarisi.svg "Özel diyagram")

İsteğin yolculuğu: Tarayıcıdan gelen istek **mongo-express'in external service**'ine ulaşır → bu servis isteği **mongo-express pod**'una iletir → pod, **MongoDB'nin internal service**'ine bağlanır → internal service isteği **MongoDB pod**'una iletir → yanıt aynı yoldan geri döner.

## Bölüm A: mongo-express + MongoDB (minikube)

```bash
minikube start
kubectl get all        # yalnızca varsayılan "kubernetes" service'i
```

### 1. Secret

MongoDB'nin root kullanıcı adı ve parolası Deployment manifestine düz metin yazılmamalı; bunları bir Secret'ta tutuyoruz. Değerler base64 ile kodlanmalı:

```bash
echo -n 'username' | base64    # dXNlcm5hbWU=
echo -n 'password' | base64    # cGFzc3dvcmQ=
```

```yaml
# mongo-secret.yaml
apiVersion: v1
kind: Secret
metadata:
  name: mongodb-secret
type: Opaque
data:
  mongo-root-username: dXNlcm5hbWU=
  mongo-root-password: cGFzc3dvcmQ=
```

```bash
kubectl apply -f mongo-secret.yaml     # Deployment'tan ÖNCE oluşturulmalı!
kubectl get secret
```

### 2. MongoDB Deployment ve internal service

Docker Hub'daki `mongo` image'ının dokümantasyonu, container'ın **27017** portunda dinlediğini ve root kullanıcısı için `MONGO_INITDB_ROOT_USERNAME` / `MONGO_INITDB_ROOT_PASSWORD` ortam değişkenlerini kullandığını söyler. Pratikte Deployment ve Service neredeyse her zaman **birlikte** olduğundan ikisini aynı dosyada `---` ile ayırarak yazıyoruz:

```yaml
# mongo.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: mongodb-deployment
  labels:
    app: mongodb
spec:
  replicas: 1
  selector:
    matchLabels:
      app: mongodb
  template:
    metadata:
      labels:
        app: mongodb
    spec:
      containers:
      - name: mongodb
        image: mongo
        ports:
        - containerPort: 27017
        env:
        - name: MONGO_INITDB_ROOT_USERNAME
          valueFrom:
            secretKeyRef:
              name: mongodb-secret
              key: mongo-root-username
        - name: MONGO_INITDB_ROOT_PASSWORD
          valueFrom:
            secretKeyRef:
              name: mongodb-secret
              key: mongo-root-password
---
apiVersion: v1
kind: Service
metadata:
  name: mongodb-service
spec:
  selector:
    app: mongodb            # pod label'ı ile eşleşir
  ports:
  - protocol: TCP
    port: 27017             # service portu
    targetPort: 27017       # containerPort ile eşleşmeli
```

```bash
kubectl apply -f mongo.yaml
kubectl get all
kubectl get pod --watch                       # ContainerCreating → Running
kubectl describe service mongodb-service      # Endpoints: <pod-IP>:27017
kubectl get pod -o wide                       # endpoint IP'sinin pod'a ait olduğunu doğrulayın
kubectl get all | grep mongodb                # yalnızca MongoDB ile ilgili nesneler
```

### 3. ConfigMap

mongo-express'in MongoDB'yi nerede bulacağını bilmesi gerekir. Veritabanı URL'si = **internal service'in adı**:

```yaml
# mongo-configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: mongodb-configmap
data:
  database_url: mongodb-service
```

### 4. mongo-express Deployment ve external service

`mongo-express` image'ı **8081** portunda dinler ve MongoDB'ye bağlanmak için üç ortam değişkeni kullanır: kullanıcı adı ve parola (Secret'tan) ve sunucu adresi (ConfigMap'ten).

```yaml
# mongo-express.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: mongo-express
  labels:
    app: mongo-express
spec:
  replicas: 1
  selector:
    matchLabels:
      app: mongo-express
  template:
    metadata:
      labels:
        app: mongo-express
    spec:
      containers:
      - name: mongo-express
        image: mongo-express
        ports:
        - containerPort: 8081
        env:
        - name: ME_CONFIG_MONGODB_ADMINUSERNAME
          valueFrom:
            secretKeyRef:
              name: mongodb-secret
              key: mongo-root-username
        - name: ME_CONFIG_MONGODB_ADMINPASSWORD
          valueFrom:
            secretKeyRef:
              name: mongodb-secret
              key: mongo-root-password
        - name: ME_CONFIG_MONGODB_SERVER
          valueFrom:
            configMapKeyRef:
              name: mongodb-configmap
              key: database_url
---
apiVersion: v1
kind: Service
metadata:
  name: mongo-express-service
spec:
  selector:
    app: mongo-express
  type: LoadBalancer        # external service: dış IP atanır
  ports:
  - protocol: TCP
    port: 8081
    targetPort: 8081
    nodePort: 30000         # dış IP'nin portu: 30000-32767 arası
```

```bash
kubectl apply -f mongo-configmap.yaml    # ConfigMap önce: Deployment ona referans veriyor
kubectl apply -f mongo-express.yaml
kubectl get pod
kubectl logs <mongo-express-pod>         # "Mongo Express server listening..." ve "Database connected"
kubectl get service
# NAME                    TYPE           CLUSTER-IP      EXTERNAL-IP   PORT(S)
# mongodb-service         ClusterIP      10.96.12.34     <none>        27017/TCP
# mongo-express-service   LoadBalancer   10.105.20.11    <pending>     8081:30000/TCP
```

İki fark göze çarpar:

- `ClusterIP` (internal service için varsayılan) servise yalnızca **dahili** bir IP verir. `LoadBalancer` da dahili bir IP verir, ama ek olarak dış isteklerin geleceği **harici bir IP** de verir. Bu yüzden internal service'in yalnızca bir portu, external service'in ise **iki portu** (`8081:30000`) vardır; üçüncü portu (`nodePort`) bunun için tanımladık.
- `EXTERNAL-IP` **`<pending>`**, çünkü minikube'dayız. Normal bir Kubernetes kurulumunda burada gerçek, public bir IP görürdünüz.

```bash
minikube service mongo-express-service   # external service'e bir URL atar ve tarayıcıyı açar
```

Tarayıcıda mongo-express sayfası açılır. Bir veritabanı oluşturun (ör. `test-db`): istek external service → mongo-express pod → `mongodb-service` → MongoDB pod yolunu izler ve sonuç geri döner.

!!! tip "Oluşturma sırası"
    **Secret → MongoDB Deployment + Service → ConfigMap → mongo-express Deployment + Service.** Referans verilen nesneler, onları kullanan Deployment'lardan önce var olmalıdır.

## Bölüm B: Production'a bir adım daha yakın

Bölüm A çalışıyor ama birkaç zayıf noktası var: her şey `default` namespace'inde, MongoDB verisi pod silinince kayboluyor, uygulama veritabanı hazır olmadan trafik alabiliyor. Anton'un "team directory" örneği bunları düzeltir: bir web uygulaması (`webapp`, port 8080) ekip üyelerinin kayıtlarını MongoDB'de saklar.

### Namespace

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: crash-course
```

Tüm nesneler `crash-course` namespace'inde. Böylece başka bir ekip kendi namespace'inde kendi `webapp`'ini çalıştırabilir ve biz kendi nesnelerimizi **birlikte listeleyip silebiliriz**. `mongodb` kısa adı da bu sayede çalışır: aynı namespace içinden DNS onu bulur.

### Beş dosya, yedi nesne

```yaml
# app-config.yaml — ConfigMap: spec yok, yalnızca data
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
  namespace: crash-course
data:
  MONGO_HOST: mongodb            # veritabanı service'inin adı
  MONGO_DB: team_directory       # açılacak veritabanı
```

```yaml
# mongo-secret.yaml — stringData: değerler düz metin; bu dosya Secret kadar özen ister!
apiVersion: v1
kind: Secret
metadata:
  name: mongo-secret
  namespace: crash-course
type: Opaque
stringData:
  MONGO_USERNAME: admin
  MONGO_PASSWORD: change-me
```

```yaml
# mongodb.yaml — PVC + Deployment + Service
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: mongo-data
  namespace: crash-course
spec:
  accessModes: ["ReadWriteOnce"]
  resources:
    requests:
      storage: 1Gi
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: mongodb
  namespace: crash-course
spec:
  replicas: 1
  strategy:
    type: Recreate            # iki MongoDB pod'u asla aynı veri dosyalarını paylaşmamalı
  selector:
    matchLabels:
      app: mongodb
  template:
    metadata:
      labels:
        app: mongodb
    spec:
      containers:
      - name: mongodb
        image: mongo:7
        ports:
        - containerPort: 27017
        env:                  # depolama boşken bu hesapla bir yönetici oluşturulur
        - name: MONGO_INITDB_ROOT_USERNAME
          valueFrom:
            secretKeyRef: {name: mongo-secret, key: MONGO_USERNAME}
        - name: MONGO_INITDB_ROOT_PASSWORD
          valueFrom:
            secretKeyRef: {name: mongo-secret, key: MONGO_PASSWORD}
        volumeMounts:
        - name: data
          mountPath: /data/db  # MongoDB verisinin klasörü
      volumes:
      - name: data
        persistentVolumeClaim:
          claimName: mongo-data
---
apiVersion: v1
kind: Service
metadata:
  name: mongodb
  namespace: crash-course
spec:
  selector:
    app: mongodb
  ports:
  - port: 27017
    targetPort: 27017
```

```yaml
# webapp.yaml — Deployment + Service
apiVersion: apps/v1
kind: Deployment
metadata:
  name: webapp
  namespace: crash-course
spec:
  replicas: 1
  selector:
    matchLabels:
      app: webapp
  template:
    metadata:
      labels:
        app: webapp
    spec:
      containers:
      - name: webapp
        image: team-directory        # uygulama kodundan build ettiğimiz image
        ports:
        - containerPort: 8080
        envFrom:
        - configMapRef:
            name: app-config         # her key bir ortam değişkeni olur
        env:
        - name: MONGO_USERNAME
          valueFrom:
            secretKeyRef: {name: mongo-secret, key: MONGO_USERNAME}
        - name: MONGO_PASSWORD
          valueFrom:
            secretKeyRef: {name: mongo-secret, key: MONGO_PASSWORD}
        readinessProbe:
          httpGet:
            path: /readyz            # yalnızca MongoDB yanıt verirse "hazırım" der
            port: 8080
          initialDelaySeconds: 2     # ilk kontrol container başladıktan 2 sn sonra
          periodSeconds: 3           # sonra her 3 sn'de bir
          timeoutSeconds: 3          # 3 sn içinde yanıt yoksa başarısız
          failureThreshold: 1        # tek başarısızlık pod'u Not Ready yapar
---
apiVersion: v1
kind: Service
metadata:
  name: webapp
  namespace: crash-course
spec:
  selector:
    app: webapp
  ports:
  - port: 80            # standart web portu
    targetPort: 8080    # Ready pod'lardan birinin 8080'ine
```

Beş dosya; **yedi nesne**: ConfigMap, Secret, PVC ve MongoDB ile uygulama için birer Deployment ve Service (artı namespace).

!!! note "Örnek image"
    `team-directory`, videodaki örnek uygulamanın kendi image'ıdır. Kendi denemenizde, `/readyz` endpoint'i sunan herhangi bir web uygulamasını kullanabilirsiniz; manifestlerin yapısı aynı kalır.

### Uygulamak ve durumu izlemek

```bash
kubectl apply -f namespace.yaml
kubectl apply -f app-config.yaml -f mongo-secret.yaml -f mongodb.yaml -f webapp.yaml
# configmap/app-config created ... (created = API server kabul edip sakladı; "Ready" değil!)
kubectl get deploy,rs,pods,pvc,pv -n crash-course
```

Controller'lar bizim yazmadığımız nesneleri oluşturur: her Deployment için bir **ReplicaSet**, her ReplicaSet için bir **pod** ve `mongo-data` claim'ine bağlanan bir **PersistentVolume**. Önce MongoDB pod'u Ready olur; MongoDB yanıt verdiğinde uygulama pod'u onu izler.

```bash
kubectl port-forward -n crash-course service/webapp 8080:80   # geçici geliştirme bağlantısı
# Tarayıcıda http://localhost:8080 → "Sam Taylor, Platform Engineer" ve "Alex Kim, SRE" kayıtlarını ekleyin
```

`kubectl port-forward` Service adını **yalnızca bir kez**, pod'larından birini seçmek için kullanır; sonra her isteği API server üzerinden **o tek pod'a** taşır.

## Dayanıklılık testleri

### Test 1: Ölçeklendirme

`webapp.yaml`'da `replicas: 1` → `2` yapıp yeniden uygulayın:

```bash
kubectl apply -f webapp.yaml
kubectl get rs,pods -n crash-course
kubectl get endpoints webapp -n crash-course    # iki ready endpoint
```

Yalnızca sayı değişti, template değil; bu yüzden **yeni bir ReplicaSet yok**: Deployment mevcut ReplicaSet'in istenen sayısını 2'ye çıkarır, ReplicaSet bir pod daha oluşturur.

### Test 2: Bir pod'u bilerek silmek

```bash
kubectl delete pod -n crash-course <port-forward'un-seçtiği-webapp-pod'u>
kubectl get pods -n crash-course -w
```

- ReplicaSet yeni adlı (ve bu çalıştırmada yeni IP'li) bir yedek oluşturur.
- Service **adını ve cluster IP'sini korur**. Silinen pod ready endpoint'lerden çıkar; diğer uygulama pod'u hizmet vermeye devam eder. Yedek pod hemen listelenir ama **not ready** olarak; readiness probe geçince ready endpoint'lere katılır.
- **Port-forward silinen pod'a bağlıydı**: sessizce çalışmaya devam eder ama bir sonraki istek başarısız olur ve `lost connection to pod` raporlar. Yeniden başlatırsınız, yine bir pod seçer. Kullanıcılar hiçbir zaman ona bağımlı değildir.
- Sam'in kaydı değişmedi: uygulama pod'unda değil, MongoDB'de yaşıyor.

### Test 3: Veritabanını durdurmak

```bash
kubectl scale deployment mongodb -n crash-course --replicas=0   # pod'u silmek yerine ölçeği sıfıra indir
kubectl get pods -n crash-course
# webapp-...   0/1   Running   0   ← Running ama Ready DEĞİL, yeniden başlatma yok
kubectl get endpoints webapp -n crash-course    # boş: trafik gönderilecek pod yok
```

Neden pod'u silmek yerine ölçeği sıfıra indirdik? **Recreate** yalnızca **güncellemeleri** sıralar; silinen bir pod'un yedeği, eskisi durmadan başlayabilirdi ve iki MongoDB pod'u asla aynı veri dosyalarını paylaşmamalıdır. Ölçek sıfırlanınca MongoDB pod'u tamamen durur. İki uygulama pod'u da **yeniden başlatılmadan** çalışmaya devam eder, ama readiness probe'ları başarısız olur (MongoDB yanıt vermiyor); böylece Service'in ready endpoint'lerinden çıkarlar.

```bash
kubectl scale deployment mongodb -n crash-course --replicas=1
```

ReplicaSet **yeni adlı** yeni bir MongoDB pod'u oluşturur. MongoDB yanıt verince **aynı iki uygulama pod'u** yeniden Ready olur. Sam'in kaydı değişmeden, Alex'in yanında geri gelir.

## Yedekler eskisinin yerini nasıl aldı?

Her yedeğin adı yeniydi. Peki her biri eskisinin yerini nasıl aldı? Beş YAML dosyasının **hiçbiri belirli bir pod'u adlandırmaz**. Label, ConfigMap ve Secret referansları **pod template'lerinde** yaşar; veritabanının template'i ise kendi dosyasında kendi nesnesi olan `mongo-data` claim'ini adlandırır. Böylece her yedek, template'inde ne varsa onunla başlar:

| Soru | Cevap |
|---|---|
| Uygulama nasıl geri geliyor? | ReplicaSet uygulamanın template'inden yeni bir pod yapar; referanslar ona aynı ayarları verir, yine `mongodb`'ye bağlanır. |
| Ona hâlâ nasıl ulaşıyoruz? | Yeni pod `app: webapp` label'ını taşır; `webapp` Service'i onu bulur ve Ready olunca trafik gönderir. |
| Sam'in kaydına ne oluyor? | Yeni veritabanı pod'u **aynı claim'i** mount eder; Sam Taylor hâlâ oradadır. |

!!! warning "Bu bir production tasarımı değildir"
    Örneğimiz tek node'da tek bir yerel veritabanıdır. Production'da yedekleme, replikasyon ve uzak depolama gerekir ([Bölüm 12](12-volume-kalici-depolama.html), [Bölüm 13](13-statefulset.html)).
