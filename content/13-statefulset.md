# StatefulSet

Deployment'lar stateless uygulamalar için mükemmeldir. Peki veritabanları gibi **durum (state) tutan** uygulamalar? Bu bölümde StatefulSet'in ne olduğunu, Deployment'tan farkını ve neden "zor" olduğunu öğreneceğiz.

<!--TOC-->

## Stateful ve stateless uygulamalar

- **Stateful uygulama**: Durumunu takip etmek için bir veri depolamaya ihtiyaç duyar. Tüm veritabanları (MySQL, Elasticsearch, MongoDB…) ve veri saklayan her uygulama stateful'dur.
- **Stateless uygulama**: Önceki etkileşimlerin kaydını tutmaz; her istek tamamen yeni, izole bir etkileşimdir ve gerekli tüm bilgiyi kendisiyle getirir. Stateless uygulamalar genellikle veriyi bir stateful uygulamaya **iletir**.

Basit bir kurulum: Node.js uygulaması MongoDB'ye bağlı. Bir istek geldiğinde Node.js uygulaması veriyi işlemek (güncellemek veya sorgulamak) için **verinin kendisine** bağlı değildir; işlemi yapar ve veriyi MongoDB'de günceller ya da sorgular. Yani Node.js **stateless**, MongoDB ise veri güncelleyen ve state'ine göre veri sorgulayan **stateful** bir uygulamadır.

| | Stateless | Stateful |
|---|---|---|
| Kubernetes bileşeni | **Deployment** | **StatefulSet** |
| Pod replikalarının durumu | Özdeş ve **birbirinin yerine geçebilir** | Özdeş değil; her biri **kendi kimliğine** sahip |
| Kalıcı depolama | Genelde yok | Neredeyse her zaman (PV/PVC ile) |

Her ikisi de aynı **container spesifikasyonuna** sahip pod'ları yönetir ve ikisi de depolamayı aynı şekilde yapılandırır (volume'ler, PVC). Ölçeklendirme de benzer şekilde yapılır. Fark, StatefulSet'in replikaları **nasıl** yarattığıdır.

## Neden stateful replikaları yönetmek daha zor?

Deployment'tan pod'lar **rastgele sırayla**, rastgele hash'lerle oluşturulur; bir Service tüm pod'lara load balance eder; ölçeği küçültürken de rastgele bir pod silinir.

Stateful uygulamalarda ise replikalar **değiştirilebilir değildir**. Bir MySQL örneğiyle düşünelim: birden çok MySQL pod'u **aynı veriyi** okuyup yazamaz; aksi hâlde veri tutarsızlığı oluşur. Bu yüzden:

- Pod'lardan yalnızca biri **yazma ve okuma** yapabilir: **master** (birincil).
- Diğerleri yalnızca **okuma** yapabilir: **slave/worker** (replika).
- Her pod **kendi fiziksel depolamasına** sahiptir (aynı ama ayrı veri replikaları) ve diğerleriyle **sürekli senkronize** olmalıdır. Master veriyi değiştirdiğinde slave'ler güncel olmak için bunu öğrenmelidir.
- Cluster'a yeni bir pod eklendiğinde, verisini **önceki pod'dan klonlar** (herhangi birinden değil, her zaman önceki pod'dan); ardından o da master ile sürekli senkronizasyona başlar.

![Veritabanı uygulamalarını ölçeklemek: yalnızca mysql-0 (master) yazar, mysql-1..3 (worker) okur. Her pod kendi PV'sinde (/data/vol/pv-N) verinin ayrı ama senkronize bir kopyasını tutar.](../assets/frames/v4-veritabani-olcekleme.jpg "Kaynak: Video 4 — TechWorld with Nana, “Kubernetes Tutorial for Beginners”, 3:07:30")

## Sticky identity: sabit kimlik

StatefulSet, pod'larının her biri için **yapışkan bir kimlik (sticky identity)** tutar. Pod'lar aynı spesifikasyondan oluşturulur ama birbirinin yerine geçemez; her birinin **yeniden zamanlamalar (rescheduling) boyunca korunan** kalıcı bir kimliği vardır. Bir pod ölüp yerine yenisi geldiğinde **aynı kimliği** alır.

Bu kimlik iki parçadan oluşur:

### 1. Sıralı (ordinal) pod adları

Deployment pod'ları rastgele hash'ler alırken StatefulSet pod'ları **sabit, sıralı adlar** alır: `$(statefulset adı)-$(sıra)`.

```text
mysql-0   ← master (ilk oluşturulan)
mysql-1   ← slave
mysql-2   ← slave
```

- **Sıralı oluşturma**: Bir sonraki pod, ancak önceki pod **çalışır durumdaysa** oluşturulur. `mysql-0` oluşturulamaz veya pending'de kalırsa `mysql-1` hiç oluşturulmaz.
- **Ters sıralı silme**: StatefulSet silinirken veya ölçeği küçültülürken pod'lar **sondan** silinir: önce `mysql-2`, o tamamen silindikten sonra `mysql-1`, en son `mysql-0`.

Bunların hepsi veri güvenliği için tasarlanmıştır.

### 2. Bireysel DNS adları

StatefulSet'teki her pod, bir yük dengeleyici Service'e ek olarak kendi **bireysel service DNS adını** alır: `$(pod adı).$(governing service adı)`. Bu, StatefulSet'e ait **governing (yönetici) service** üzerinden sağlanır; genellikle bir **headless service**'tir ([Bölüm 14](14-service.html#headless-service)).

Pod yeniden başladığında **IP adresi değişir**, ama **adı ve endpoint'i (DNS adı) aynı kalır**. Bu sabit ad ve DNS sayesinde master pod yeniden başladığında da master olarak kalır.

## Depolama ve kalıcılık

Teknik olarak, veri kalıcılığı olmadan da bir StatefulSet çalıştırabilirsiniz: replikalar arası replikasyon ve senkronizasyon kalıcı depolama olmadan da çalışır, çünkü yeni pod'lar verisini önceki pod'dan klonlar. Ama **tüm pod'lar aynı anda ölürse** tüm veri kaybolur. Bu yüzden veri kalıcılığını yine de yapılandırmalısınız.

![StatefulSet, her replikaya kendi depolama claim'ini verir: db-0 → data-db-0. Bu Deployment'tan farklı bir yaklaşım.](../assets/frames/v2-statefulset-pvc.jpg "Kaynak: Video 2 — Anton Putra, “Kubernetes Explained for Beginners”, 12:10")

- StatefulSet her replika için **ayrı bir PVC** oluşturur (`volumeClaimTemplates` ile). Adlar `data-db-0`, `data-db-1` gibi pod adlarıyla eşleşir.
- Her pod'un PV'si, durumunu tutan bilgilerle (verinin yanında pod'un kendi state'iyle: master mı slave mi vb.) birlikte saklanır.
- Pod öldüğünde ve yerine yenisi geldiğinde, **aynı kimlikteki** yeni pod'a **aynı PV yeniden bağlanır** ve pod kaldığı yerden devam eder.
- Bu yeniden bağlamanın çalışabilmesi için PV'ler **uzak depolama** olmalıdır: pod başka bir node'da yeniden başlayabilir; yerel depolama belirli bir node'a bağlıdır.

```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: db
spec:
  serviceName: db            # governing (headless) service
  replicas: 3
  selector:
    matchLabels:
      app: db
  template:
    metadata:
      labels:
        app: db
    spec:
      containers:
      - name: mongo
        image: mongo:7
        ports:
        - containerPort: 27017
        volumeMounts:
        - name: data
          mountPath: /data/db
  volumeClaimTemplates:      # her replika için ayrı bir PVC: data-db-0, data-db-1, ...
  - metadata:
      name: data
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 1Gi
```

## StatefulSet her şeyi sizin yerinize yapmaz


!!! danger "StatefulSet veriyi replike etmez"
    StatefulSet; **sıralı adlar, sabit DNS ve replika başına depolama** sağlar. Ama **verinin kendisini kopyalamaz.** Replikalar arası replikasyonu (master-slave kurulumu, senkronizasyon) veritabanının kendisi kurmalıdır; bunu siz yapılandırırsınız.

Stateful uygulamaları container ortamlarında dağıtmak **zordur**. Klonlama ve veri senkronizasyonunu yapılandırmanız, uzak depolamayı kurmanız, yedeklemeyi yönetmeniz gerekir. Bu yüzden stateful uygulamalar container ortamları için mükemmel aday değildir; Docker ve Kubernetes'in, tamamen stateless olan veya yalnızca biraz state tutan uygulamalarda harika olduğunu söyleyebiliriz.

!!! tip "Yaygın uygulama"
    Pek çok ekip veritabanlarını Kubernetes cluster'ının **dışında** (yönetilen bir veritabanı servisi veya ayrı sunucularda) barındırır ve cluster içinde yalnızca stateless uygulamaları çalıştırır.

![StatefulSet ve Deployment karşılaştırması](../assets/diagrams/statefulset-vs-deployment.svg "Özel diyagram")
