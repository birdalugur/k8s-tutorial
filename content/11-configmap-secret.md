# ConfigMap ve Secret

Uygulamanızın ayarlara ihtiyacı var: veritabanı nerede, hangi veritabanı açılacak, kullanıcı adı ve parola ne? Bu bölümde bu ayarları image'ın ve container'ın **dışında** tutmanın Kubernetes yolunu öğreneceğiz.

<!--TOC-->

## Yapılandırma neden image'ın dışında olmalı?

Üç farklı açıdan aynı sorun:

- **Image içine gömülü ayarlar**: Uygulama, veritabanı adresini genellikle bir `application.properties` dosyasında veya bir ortam değişkeninde tutar; bu da çoğunlukla **build edilmiş image'ın içindedir**. Veritabanı service'inin adı `mongo-db-service`'ten `mongodb`'ye değişirse uygulamayı yeniden build etmeniz, image'ı registry'ye push etmeniz, pod'unuzda yeni image'ı çekip her şeyi yeniden başlatmanız gerekir. Veritabanı URL'si gibi küçük bir değişiklik için epey zahmetli.
- **Parolalar image'ın içinde gezer**: Parola image'a gömülürse **image'ın her kopyasıyla birlikte dolaşır**.
- **Container içindeki değişiklikler kaybolur**: [Bölüm 5](05-pod-ve-kubectl.html)'teki "boşuna egzersizde" `nginx.conf`'u container'ın içine kopyalamıştık; container ve pod gidince dosya da gitti.

Demek ki yapılandırma **başka bir yerde** olmalı.

## ConfigMap

**ConfigMap**, sıradan ayarları **key-value** olarak, image'ın dışında tutan bir Kubernetes nesnesidir. Pod'larla aynı şekilde manifest ile oluşturulan ayrı bir kaynak türüdür. İçine şunları koyabilirsiniz:

- Veritabanı veya diğer servislerin URL'leri,
- Ortam değişkenleri,
- Tüm yapılandırma dosyaları (ör. `nginx.conf`) — gelecekteki pod sürümlerinin nasıl yapılandırılacağına dair değişebilecek her şey.

ConfigMap'i pod'a **bağlarsınız**; pod, ConfigMap'in içerdiği veriyi alır. Service adı değişirse yalnızca ConfigMap'i güncellersiniz; yeni image build etme döngüsüne girmezsiniz. Üstelik **bir ConfigMap'i istediğiniz kadar pod'a bağlayabilirsiniz**: aynı yapılandırmayı gerektiren birçok özdeş pod için değişikliği **tek bir yerde** yaparsınız.

!!! note "ConfigMap'e ne koymamalı?"
    ConfigMap içeriği nesnenin içinde **düz metin** olarak durur. Büyük şeyler (ör. veritabanı verisi) buraya konmaz; o tamamen başka bir konu olan **kalıcı depolamanın** işidir ([Bölüm 12](12-volume-kalici-depolama.html)).

### ConfigMap oluşturmak

**Dosyadan (imperative):**

```bash
cat > heroes.txt <<'TXT'
Superman
Batman
Wonder Woman
Flash
TXT
kubectl create configmap dem-heroes --from-file=heroes.txt   # kısaltma: kubectl create cm ...
kubectl get cm
# NAME         DATA   AGE
# dem-heroes   1      5s
kubectl describe cm dem-heroes     # dosya içeriği nesnenin içinde metin olarak görünür
```

`DATA 1`, içinde bir parça veri olduğunu gösterir. Bir ConfigMap'e birden çok şey koyabilir misiniz? Evet. İnsanlar bunu sık yapar mı? Ortam değişkenleri dışında pek değil.

**Literal değerlerden:**

```bash
kubectl create configmap app-config --from-literal=database_host=mongodb --from-literal=database_name=team_directory
```

**Manifestle (declarative):** ConfigMap'in `spec`'i ve `type`'ı yoktur (tek bir ConfigMap türü vardır); yalnızca bir `data` bölümü vardır:

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: mongodb-configmap
data:
  database_url: mongodb-service       # değer = MongoDB service'inin adı
```

Veritabanı URL'si, MongoDB **Service'inin adının** ta kendisidir; cluster DNS bu adı çözer.

## ConfigMap'i ortam değişkeni olarak kullanmak

### Tek bir key: configMapKeyRef

```yaml
    spec:
      containers:
      - name: mongo-express
        image: mongo-express
        env:
        - name: ME_CONFIG_MONGODB_SERVER
          valueFrom:
            configMapKeyRef:          # camelCase!
              name: mongodb-configmap # ConfigMap'in adı
              key: database_url       # ConfigMap'teki key
```

### Tüm key'ler: envFrom

ConfigMap'teki **her key** ayrı bir ortam değişkeni olur:

```yaml
      containers:
      - name: webapp
        image: team-directory
        envFrom:
        - configMapRef:
            name: app-config     # database_host, database_name → ortam değişkenleri
```

## ConfigMap'i volume olarak bağlamak

Docker volume'leriyle deneyiminiz varsa bu %100 aktarılabilir. Değilse adım adım:

1. ConfigMap (içinde config dosyası olan) pod'a bir **volume** olarak bağlanır (pod seviyesi).
2. Volume, container'a belirli bir **mount noktasında** bağlanır: container içindeki herhangi bir dizin.

![ConfigMap (nginx.conf) önce pod'a bir volume olarak, sonra bu volume container içindeki bir dizine bağlanır.](../assets/frames/v3-configmap-volume.jpg "Kaynak: Video 3 — Alta3 Research, “Kubernetes Zero to Hero”, 1:07:30")

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: demo-pod
spec:
  volumes:                     # (1) pod seviyesi: spec altında, "containers" ile aynı hizada
  - name: dc-heroes            # benzersiz olduğu sürece istediğiniz ad
    configMap:                 # büyük M'ye dikkat!
      name: dem-heroes         # oluşturduğumuz ConfigMap
  containers:
  - name: nginx
    image: nginx
    volumeMounts:              # (2) container seviyesi: "image" ile aynı hizada
    - name: dc-heroes          # bağlanacak volume'ün adı (aynen)
      mountPath: /heroes       # container içindeki dizin
```

```bash
kubectl apply -f pod.yaml
kubectl exec -it demo-pod -- ls /heroes        # heroes.txt
kubectl exec -it demo-pod -- cat /heroes/heroes.txt
```

- `mountPath` olarak var olmayan bir dizin seçerseniz (`/heroes` NGINX container'ında elbette yoktur) **otomatik oluşturulur**.
- Zincir: mount path → volume → ConfigMap → içindeki dosya (`heroes.txt`).
- ConfigMap var olduğu sürece pod'u istediğiniz kadar silip yeniden oluşturabilirsiniz; dosya her seferinde o dizinde olacaktır.
- Girinti ve büyük/küçük harf konusunda çok dikkatli olun. Sınav için hayatta kalma ipucu: `kubernetes.io`'daki ConfigMap sayfasından bunların hepsi yazılmış hazır bir manifest alın.

### Sık yapılan hata: mountPath mevcut dizinin üzerine yazar

`heroes.txt`'nin zaten var olan bir dizinde, örneğin `nginx.conf`'un bulunduğu `/etc/nginx` içinde görünmesini isteyelim ve `mountPath: /etc/nginx` yazalım:

```bash
kubectl apply -f pod.yaml
kubectl get pods          # STATUS: Error / CrashLoopBackOff
kubectl describe pod demo-pod   # "Back-off restarting failed container" — sebebi söylemiyor
kubectl logs demo-pod
# ... open() "/etc/nginx/nginx.conf" failed (2: No such file or directory)
```

`describe` burada yardımcı olmaz; ama `kubectl logs` konuşur: NGINX `nginx.conf`'u açamamış. Volume'ü tam da o dizine koymamız tesadüf değil: **mountPath mevcut dizinin üzerine yazar** (içeriğini gizler). `mountPath: /etc/nginx/heroes.txt` yazmak da çözüm değildir; bu, `heroes.txt` **adında bir dizin** oluşturur.

**Çözüm: `subPath`.** ConfigMap'in tüm içeriğini tüm dizine eşlemek yerine, ConfigMap'teki **yalnızca bir dosyayı** hedef dizindeki bir dosyaya bağlar:

```yaml
    volumeMounts:
    - name: dc-heroes
      mountPath: /etc/nginx/heroes.txt   # hedef DOSYA
      subPath: heroes.txt                # ConfigMap içindeki dosya (key)
```

Artık `heroes.txt`, `/etc/nginx` içindeki diğer dosyalarla barış içinde yan yana durur. **Başka dosyaların bulunduğu bir dizine yazmanız gerekiyorsa `subPath` kullanın**; aksi hâlde tüm dizini silip süpürür.

## Secret

Harici yapılandırmanın bir parçası da veritabanı kullanıcı adı ve parolasıdır; bunlar da dağıtım sürecinde değişebilir. Ama parolayı veya diğer kimlik bilgilerini bir ConfigMap'e düz metin olarak koymak güvensiz olur. Bunun için **Secret** vardır.

- Secret, ConfigMap ile **aynı fikirdir**, ama gizli değerler içindir: parolalar, token'lar, anahtarlar, sertifikalar — başkalarının erişmesini istemediğiniz şeyler.
- Ayrı tutulur ki **erişimi daha sıkı sınırlanabilsin**.
- Oluşturma süreci ConfigMap ile neredeyse aynıdır; ConfigMap gibi pod'a bağlarsınız ve **ortam değişkeni** veya **dosya** (volume) olarak kullanırsınız (ör. tüm yapılandırma dosyaları veya sertifikalar).

### Secret'lar şifreli değildir!

!!! danger "base64 bir kodlamadır, şifreleme değil"
    Secret değerleri Kubernetes API üzerinden **base64** ile kodlanmış görünür. Base64 bir **encoding**'dir, **encryption** değil: Secret'ı okuma izni olan herkes onu çözebilir. Secret'lar kutudan çıktığı gibi şifrelenmez; API server aracılığıyla **etcd**'de saklanır ve API erişimi olan (ör. kubectl ile) herkes görebilir, değiştirebilir.

Bir Secret'ı gerçekten koruyan iki şey vardır; ikisi de cluster'da kurulur:

1. **Kimin okuyabileceğini sınırlamak** (RBAC ile).
2. **etcd'de saklanan veri için şifrelemeyi (encryption at rest) açmak** veya kendi şifreleme çözümünüzü kullanmak. Kubernetes bunun için kendi çözümünüzü getirmenizi bekler; bunu yapmanın pek çok yolu var. (CKA/CKAD sınavında şifreleme kurmanız istenmez.)

### Secret türleri

| `type` | Kullanım |
|---|---|
| `Opaque` | **Varsayılan**, en temel key-value Secret. "Rastgele bir dosya, içini kimse görmesin" türü genel amaçlı Secret. Çoğunlukla bunu kullanırsınız. |
| `kubernetes.io/basic-auth` | Kullanıcı adı/parola kimlik doğrulaması |
| `kubernetes.io/ssh-auth` | SSH kimlik doğrulaması |
| `kubernetes.io/tls` | TLS sertifikası ve anahtarı ([Ingress](15-ingress.html)'te kullanacağız) |
| `kubernetes.io/dockerconfigjson` | Özel registry'den image çekmek için kimlik bilgileri |
| `kubernetes.io/service-account-token` | ServiceAccount token'ı (cluster tarafından oluşturulur) |

### Secret manifesti ve base64

`data` altındaki değerler düz metin **değil**, base64 ile kodlanmış olmalıdır:

```bash
echo -n 'username' | base64      # dXNlcm5hbWU=
echo -n 'password' | base64      # cGFzc3dvcmQ=
```

!!! warning "-n seçeneğini unutmayın"
    `-n`, `echo`'nun sona satır sonu eklemesini engeller. Unutursanız satır sonu da kodlanır ve kimlik doğrulama çalışmaz.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: mongodb-secret
type: Opaque
data:
  mongo-root-username: dXNlcm5hbWU=
  mongo-root-password: cGFzc3dvcmQ=
```

Kodlamayı Kubernetes'e bırakmak isterseniz değerleri `stringData` altında düz metin olarak da yazabilirsiniz. Her iki durumda da **Secret manifestinin kendisi Secret kadar özen gerektirir**: parolalar orada okunabilir (veya kolayca çözülebilir) hâldedir; bu dosyayı herkese açık bir Git deposuna koymayın. Deployment manifestleri ise yalnızca **referans** içerir, değerleri değil; bu yüzden onları depoya koymak güvenlidir.

Imperative olarak (ConfigMap'teki `--from-literal` gibi):

```bash
kubectl create secret generic mysql-secret --from-literal=password=alta3
```

### Secret'ı ortam değişkeni olarak kullanmak

MySQL image'ı `MYSQL_ROOT_PASSWORD` ortam değişkenini tanır. Parolayı manifeste düz metin yazmak (`value: alta3`) — "hiç kimse demedi"; güvenlik ekibi o an kriz geçirir. Bunun yerine değeri Secret'tan alırız:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: mysql-secret
type: kubernetes.io/basic-auth
stringData:
  password: alta3
---
apiVersion: v1
kind: Pod
metadata:
  name: mysql
spec:
  containers:
  - name: mysql
    image: mysql:8
    env:
    - name: MYSQL_ROOT_PASSWORD
      valueFrom:
        secretKeyRef:
          name: mysql-secret    # Secret'ın adı (kubectl get secrets)
          key: password         # Secret içindeki key
```

```bash
kubectl apply -f mysql.yaml
kubectl describe secret mysql-secret   # "password: 5 bytes" — değeri GÖSTERMEZ
kubectl get pods -w                    # -w: değişiklikleri canlı izle (container'lar her zaman anında açılmaz)
kubectl exec -it mysql -- sh -c 'echo $MYSQL_ROOT_PASSWORD'
# alta3   ← Secret'lar şifrelenmiş değildir!
```

`describe` değeri göstermez ama bu güvenlik sağlamaz: nesnenin içine bakarak (`kubectl get secret mysql-secret -o yaml` + base64 çözme) parolayı görebilirsiniz.

!!! info "Secret ve ConfigMap birbirinin yerine kullanılabilir"
    Burada Secret ile yaptığınız her şey (`env`, `envFrom` → `secretRef`, volume olarak bağlama) ConfigMap ile de yapılabilir; tersi de geçerlidir.

## İki kural: namespace ve oluşturma sırası

1. **Secret'lar ve ConfigMap'ler namespace'e aittir** (pod'lar gibi). Onları kullanacak pod'larla **aynı namespace'te** olmalıdırlar.
2. **Oluşturma sırası önemlidir.** Var olmayan bir Secret'a veya ConfigMap'e referans veren bir Deployment oluşturursanız pod başlamaz (`CreateContainerConfigError`). Önce Secret/ConfigMap'i, sonra Deployment'ı uygulayın.

![ConfigMap ve Secret'ın pod'a ortam değişkeni ve volume olarak bağlanma yolları](../assets/diagrams/configmap-secret-baglama.svg "Özel diyagram")
