# Deployment ve ReplicaSet

"Uygulama nasıl geri gelir?" sorusunun cevabı bu bölümde. Pod'ların hepsi eninde sonunda ölür: trafik dalgalanmaları, hatalar, güncellemeler, node arızaları… Pod'ların kalıcı olmasını beklememelisiniz; ama bir pod gittiğinde **yerine yenisinin gelmesini** istersiniz. Bunu sağlayan nesneler **Deployment** ve onun altındaki **ReplicaSet**'tir.

<!--TOC-->

## Neden çıplak pod yetmez?

- Çıplak bir pod'u silerseniz **geri gelmez**; "kurşun geçirmez" olmaktan çok uzaktır.
- Tek bir uygulama pod'una güveniyorsanız, pod çöktüğünde ya da yeni bir image build ettiğiniz için yeniden başlatmanız gerektiğinde kullanıcılar uygulamaya erişemez: **kesinti (downtime)** olur.

Dağıtık sistemlerin ve container'ların avantajı burada devreye girer: tek bir uygulama pod'una güvenmek yerine her şeyi **birden çok sunucuda replike ederiz**. Başka bir node'da uygulamamızın bir kopyası (replica, klon) çalışır ve o da aynı Service'e bağlıdır. Ama ikinci replikayı oluşturmak için ikinci bir pod yaratmazsınız; bunun yerine pod'unuz için bir **blueprint (şablon)** tanımlar ve **kaç replika** istediğinizi belirtirsiniz. Bu blueprint bileşeni **Deployment**'tır.

- Pod, container'ların üzerindeki bir soyutlama katmanıdır; **Deployment da pod'ların üzerindeki bir soyutlama katmanıdır**: pod'larla etkileşmeyi, onları replike etmeyi ve başka yapılandırmalar yapmayı kolaylaştırır.
- **Pratikte pod'larla değil Deployment'larla çalışırsınız**: replika sayısını orada belirtir, gerektiğinde ölçeklersiniz.
- Replikalardan biri ölürse Service istekleri diğerine iletir; uygulama kullanıcı için erişilebilir kalır.

!!! note "Veritabanları için Deployment uygun mu?"
    Durumu (state) olan veritabanları birden çok replika ile çalışacaksa genellikle Deployment yerine **StatefulSet** kullanılır ([Bölüm 13](13-statefulset.html)). Tek replikalı bir veritabanı ise Deployment ile çalıştırılabilir (aşağıdaki **Recreate** stratejisine bakın).

## Katmanlar: Deployment → ReplicaSet → Pod → Container

Herkesin söylediği ama teknik olarak tam doğru olmayan bir şey vardır: "Deployment'lar pod oluşturur." Aslında:

1. **Deployment**, bir uygulamayı **aynı pod'lardan oluşan bir küme** olarak çalıştıran nesnedir. Bir **pod template** (her pod'un yapıldığı tarif) ve bir **replica sayısı** tutar.
2. Deployment pod'ları kendisi oluşturmaz; bir **ReplicaSet** oluşturur.
3. **ReplicaSet**'in tek bir görevi vardır: belirtilen sayıda **aynı pod'u** çalışır tutmak. Controller'ı kendine ait pod'ları sayar; biri silinir veya bozulursa sayı eksik kalır ve ReplicaSet template'ten **yeni bir pod** oluşturur.
4. Pod'un hangi node'a gideceğine (aksi belirtilmedikçe) **scheduler** karar verir. ReplicaSet, istenen sayıda replika var olduğu sürece pod'ların nerede olduğuyla ilgilenmez.
5. Pod da yine container'ın soyutlamasıdır.

![Deployment, desired state'i "2 wanted · 1 running" olan bir ReplicaSet oluşturur; ReplicaSet eksik pod'u template'ten yaratır.](../assets/frames/v2-deployment-replicaset.jpg "Kaynak: Video 2 — Anton Putra, “Kubernetes Explained for Beginners”, 06:55")

![Deployment, ReplicaSet ve Pod hiyerarşisi; isimlendirme kuralı ve rolling update sırasında iki ReplicaSet](../assets/diagrams/deployment-hiyerarsi.svg "Özel diyagram")

Deployment'ın altındaki her şey Kubernetes tarafından **otomatik** yönetilir. Pratikte bir ReplicaSet'i asla kendiniz oluşturmaz, silmez veya güncellemezsiniz; örneğin image'ı değiştirmek istiyorsanız bunu pod'da değil **Deployment'ta** yaparsınız. ReplicaSet'ler Kubernetes'in ilk günlerinden beri olan, Deployment'lardan **çok daha eski** bir kaynaktır; ama onları üretimde değiştirmek baş ağrısıydı. Deployment'lar ReplicaSet'lerin yapabildiği her şeyi yapar, üstüne **sürüm kontrolü** (rollout ve rollback) ekler.

## Imperative olarak Deployment oluşturmak

`kubectl create` yardım listesinde `pod` yoktur; çünkü pratikte pod'ları doğrudan oluşturmazsınız:

```bash
kubectl create deployment nginx-depl --image=nginx    # Docker Hub'dan en son nginx image'ı
kubectl get deployment
# NAME         READY   UP-TO-DATE   AVAILABLE   AGE
# nginx-depl   0/1     1            0           4s
kubectl get pod
# NAME                          READY   STATUS              RESTARTS   AGE
# nginx-depl-5c8bf76b5b-7xk2p   0/1     ContainerCreating   0          6s
kubectl get replicaset          # kısaltması: rs
# NAME                    DESIRED   CURRENT   READY   AGE
# nginx-depl-5c8bf76b5b   1         1         1       30s
```

Bu en minimal Deployment yapılandırmasıdır: yalnızca ad ve image; geri kalanı varsayılanlardır. Pod adının yapısına dikkat edin:

```text
nginx-depl  -  5c8bf76b5b  -  7xk2p
<deployment>   <replicaset>   <pod'a özgü rastgele ek>
```

Sondaki rastgele karakterler her pod'un benzersiz bir ada sahip olmasını sağlar; bir pod'un Deployment (veya benzeri) tarafından yaratıldığının **kesin işaretidir**. Aynı ReplicaSet'e ait pod'ların ortadaki değeri paylaştığını görerek hangi pod'u hangi ReplicaSet'in yarattığını bir bakışta anlarsınız.

## Ölçekleme ve self-healing

```bash
kubectl create deployment demo-deploy --image=nginx
kubectl scale deployment demo-deploy --replicas=3     # 1'den 3'e
kubectl get pods -w                                   # iki yeni pod "savaşa katılır"
kubectl delete pods --all                             # hepsini sil!
kubectl get pods                                      # Deployment hepsini yeniden yarattı
kubectl scale deployment demo-deploy --replicas=1     # geri ölçekle
```

Deployment'ların en büyük iki avantajını şimdiden gördünüz:

1. **Ölçekleme**: pod sayısını artırıp azaltabilirsiniz.
2. **Self-healing**: pod'larınız ölmemesi gerekirken ölürse Deployment onları geri getirir. Kural her zaman aynıdır: **ne fazla ne eksik**, tam istenen sayı.

Bir Deployment'ın pod'larından gerçekten kurtulmanın tek yolu **Deployment'ı silmek** ya da **replika sayısını sıfıra indirmektir**.

## Deployment manifesti

Bir Deployment manifesti ilk bakışta uzundur ama içinde bildiğiniz bir pod manifesti vardır. Pod manifestinden pod'un **adı** çıkarılır (pod'lar Deployment'ın adını alır); üstüne Deployment'a ait kısımlar eklenir.

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:                 # (1) Deployment'ın metadata'sı
  name: nginx-deployment
  labels:                 # Deployment'ın kendi label'ları (opsiyonel)
    app: nginx
spec:                     # (2) Deployment'ın spec'i
  replicas: 3             # kaç pod
  selector:
    matchLabels:
      app: nginx          # "Bu label'ı taşıyan her pod bana aittir"
  template:               # pod blueprint'i: yapılandırma içinde yapılandırma
    metadata:             # (3) Pod'un metadata'sı (ad yok!)
      labels:
        app: nginx        # ZORUNLU: selector ile eşleşmeli
    spec:                 # (4) Pod'un spec'i
      containers:
      - name: nginx
        image: nginx:1.16
        ports:
        - containerPort: 80
```

- Manifestte **iki `metadata`** ve **iki `spec`** bölümü vardır; karıştırmayın. Üstteki Deployment'a, `template` altındaki pod'a aittir.
- `template`, Deployment'ın oluşturacağı pod'ların şablonudur: hangi image, hangi port, container'ın adı…
- `selector.matchLabels`, Deployment'ın hangi pod'ları sahipleneceğini belirler. Template'in pod'lara `app: nginx` label'ını koyması **zorunludur**; aksi hâlde pod'lar Deployment tarafından tanınmaz (ve API server böyle bir Deployment'ı reddeder).

```bash
kubectl apply -f nginx-deployment.yaml
# deployment.apps/nginx-deployment created
kubectl get pods -L app       # app sütunu: hepsi "nginx"
```

`replicas` değerini manifestte `3`'ten `2`'ye değiştirip yeniden `kubectl apply` yaparsanız `deployment.apps/nginx-deployment configured` mesajını alır ve replika sayısının değiştiğini görürsünüz — tıpkı `kubectl scale` gibi.

!!! info "Yalnızca replika sayısı değişirse yeni ReplicaSet oluşmaz"
    Yalnızca sayı değiştiğinde template değişmediği için **yeni ReplicaSet oluşturulmaz**: Deployment mevcut ReplicaSet'inin istenen sayısını artırır, ReplicaSet de eksik pod'u yaratır. Yeni bir ReplicaSet yalnızca **pod template değiştiğinde** oluşur.

### Label'ı kaldırınca ne olur?

Deployment'ın pod'larından birinden `app` label'ını kaldıralım:

```bash
kubectl label pod nginx-deployment-7d64f4b574-fklxj app-
kubectl get pods -L app
```

Deployment, label'ını kaybeden pod'u aramaya gitmez; **o pod'un gittiğini varsayar** ve yerine yepyeni bir pod oluşturur (label'sız pod sahipsiz olarak çalışmaya devam eder). Label'ı aynı pod'a geri koyarsanız artık bir pod fazladır; Deployment "ne fazla ne eksik" kuralı gereği fazlalığı siler (videodaki denemede orijinal pod korundu).

## Image güncellemek: kubectl edit

```bash
kubectl edit deployment nginx-depl
```

Kubernetes'in otomatik ürettiği yapılandırma dosyası bir editörde açılır (komut satırında yalnızca iki seçenek verdik, gerisi varsayılan). `image` alanını bulun, sürümü sabitleyin (ör. `nginx:1.16`) ve kaydedin. Ardından:

```bash
kubectl get pod          # eski pod Terminating, yenisi birkaç saniye önce başladı
kubectl get replicaset   # eski ReplicaSet'te 0 pod, yeni bir ReplicaSet oluştu
```

Deployment yapılandırmasını düzenlediniz; **altındaki her şey otomatik güncellendi**. Kubernetes'in sihri budur. Oluşturma, güncelleme, silme (CRUD) işlemleri **Deployment seviyesinde** yapılır, altındaki her şey otomatik olarak takip eder.

## Rolling update ve rollback

Çoğu nesnede çalışan bir kaynağa manifest değişikliği uygulamaya çalışırsanız sık sık hata alırsınız; ama **Deployment'lar değişimi bekler, değişim için tasarlanmıştır**.

### Rolling update nasıl çalışır?

Pod template'inde temel bir değişiklik yaptığınızda (ör. yeni image) Deployment mevcut ReplicaSet'i **düzeltmez**; **ikinci, yeni bir ReplicaSet** oluşturur. Varsayılan strateji olan **RollingUpdate** ile:

1. Bir pod **ileri atılır (surge)**: 3 yerine 4 pod olur.
2. Eski pod'lardan biri silinir.
3. Yeni bir pod eklenir, eski bir pod silinir… ve bu böyle devam eder.

Hiçbir anda istenen sayının (3) altına düşülmez; değişiklik **kesintisiz** yapılır. Bu sürece **rollout** denir. Kısa bir süre iki sürüm arasında bölünmüş olabilirsiniz; basit değişiklikler için Deployment'lar tam da bunun için tasarlanmıştır.

![Rolling update, 1. aşama: Deployment yeni bir ReplicaSet (ReplicaSet02) oluşturur ve ilk yeni pod'u başlatır; eski ReplicaSet'in pod'ları adım adım azaltılır.](../assets/frames/v3-rolling-update.jpg "Kaynak: Video 3 — Alta3 Research, “Kubernetes Zero to Hero”, 1:51:30")

```mermaid
sequenceDiagram
    participant D as Deployment
    participant O as ReplicaSet v1 (eski)
    participant N as ReplicaSet v2 (yeni)
    Note over O: 3 pod çalışıyor
    D->>N: oluştur (yeni template)
    D->>N: scale 0 → 1 (surge: toplam 4)
    D->>O: scale 3 → 2
    D->>N: scale 1 → 2
    D->>O: scale 2 → 1
    D->>N: scale 2 → 3
    D->>O: scale 1 → 0
    Note over N: 3 yeni pod — hiçbir anda 3'ün altına düşülmedi
```

### Demo: 10 pod'a ikinci container eklemek

```bash
kubectl apply -f demo-deploy.yaml     # replicas: 10, tek container (nginx)
kubectl get rs                        # ilk ve tek ReplicaSet
```

Şimdi template'e ikinci bir container ekleyelim (ör. `redis`). **Çalışan pod'lara yeni container eklenemez**, bu yüzden yeni pod'lar gerekir:

```yaml
    spec:
      containers:
      - name: nginx
        image: nginx
      - name: redis
        image: redis
```

```bash
kubectl apply -f demo-deploy.yaml
kubectl get rs -w     # yeni ReplicaSet'in pod sayısı artarken eskisininki azalır
```

Sonunda 10 pod'un tamamı yeniden oluşturulur ve hepsinde iki container (`READY 2/2`) bulunur.

### Revizyon geçmişi ve geri alma

```bash
kubectl rollout history deployment demo-deploy   # kaç revizyondan geçti
kubectl rollout undo deployment demo-deploy      # bir önceki revizyona dön
kubectl rollout status deployment demo-deploy    # rollout'un ilerleyişini izle
```

Geri alma mümkündür, çünkü Deployment'ın tek yapması gereken eski ReplicaSet'i yeniden kullanmaktır: süreç tersine işler; yeni ReplicaSet'ten pod'lar teker teker silinirken eskisine eklenir ve sonunda eski ReplicaSet'te 10, yenisinde 0 pod kalır.

## Recreate stratejisi

RollingUpdate her zaman uygun değildir. Örneğin tek replikalı bir MongoDB'yi, her seferinde **aynı PersistentVolumeClaim**'i bağlayan bir Deployment ile çalıştırıyorsanız, eski pod durmadan yenisinin başlaması **iki MongoDB pod'unun aynı veri dosyalarını paylaşması** demektir — bu asla olmamalıdır. Bu durumda **Recreate** stratejisi kullanılır: güncellemede **eski pod durur, sonra yenisi başlar**.

```yaml
spec:
  replicas: 1
  strategy:
    type: Recreate      # varsayılan: RollingUpdate
```

Bedeli: veritabanı kısa bir süre **erişilemez** olur.

## Deployment'ı silmek

```bash
kubectl delete deployment mongo-depl
kubectl get pod          # pod Terminating
kubectl get replicaset   # ReplicaSet de gitti
```

Deployment silindiğinde altındaki ReplicaSet'ler ve pod'lar da otomatik olarak silinir.
