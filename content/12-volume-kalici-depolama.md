# Volume ve Kalıcı Depolama

"Verimize ne olur?" sorusunun cevabı bu bölümde. Bir MySQL veya MongoDB pod'u düşünün: veri eklenir, güncellenir, belki yeni bir veritabanı ve kullanıcı oluşturulur. Ama **varsayılan olarak pod yeniden başladığında bütün bu değişiklikler kaybolur**; çünkü Kubernetes kutudan çıktığı gibi veri kalıcılığı sağlamaz. Bunu, veri saklaması gereken her uygulama için **açıkça yapılandırmanız** gerekir.

<!--TOC-->

## Container dosya sistemi neden yetmez?

MongoDB verisini tek bir klasörde, `/data/db` içinde dosyalar olarak saklar. Varsayılan olarak bu klasör container'ın **kendi dosyalarında** yaşar ve bu dosyalar container ile birlikte yok olur. Yerine gelen container image'dan sıfırdan başlar: boş bir veritabanı. Ayrıca container'lar küçük olmalıdır; gigabaytlarca veriyi container içine koymayız. Veri **container'ın dışında** yaşamalıdır.

## Kalıcı depolamanın gereksinimleri

Veritabanı depolamasının güvenilir olması için üç gereksinim vardır:

1. **Pod yaşam döngüsünden bağımsız olmalı**: pod ölüp yenisi oluşturulduğunda depolama hâlâ orada olmalı ki yeni pod öncekinin kaldığı yerden devam edebilsin.
2. **Tüm node'larda erişilebilir olmalı**: yeni pod'un hangi node'da başlayacağını bilemezsiniz; güncel veri her node'dan erişilebilir olmalı.
3. **Cluster çökmesinden bile sağ çıkmalı**: yüksek erişilebilir (highly available) olmalı.

Veritabanı dışında bir kullanım da vardır: uygulamanızın önceden yapılandırılmış bir **dizine** dosya yazıp okuması (oturum dosyaları, yapılandırma dosyaları vb.).

## Volume kavramı

Özünde bir **volume**, içinde belki veri bulunan ve bir pod'daki container'ların erişebildiği **bir dizindir**. O dizinin nasıl kullanılabilir hâle geldiği, hangi depolama ortamının onu desteklediği ve içeriği, kullandığınız **volume türüne** bağlıdır.

- Pod, `spec.volumes` altında hangi volume'leri sağlayacağını belirtir (**pod seviyesi**).
- Container, `volumeMounts` altında o depolamayı container içindeki hangi yola (`mountPath`) bağlayacağını belirtir (**container seviyesi**). Uygulama bu yoldan depolamaya erişir.
- Pod'da birden çok container varsa volume'ü hangilerine bağlayacağınıza karar verirsiniz.

Volume, fiziksel bir sabit diskteki depolamayı pod'unuza bağlar. Bu depolama **yerel** (pod'un çalıştığı aynı node'da) veya **uzak** (cluster'ın dışında: bulut depolama ya da cluster'ın parçası olmayan kendi on-premise depolamanız) olabilir.

!!! danger "Kubernetes verinizi yönetmez"
    Depolamayı, Kubernetes cluster'ına takılmış **harici bir sabit disk** gibi düşünün. Kubernetes cluster'ı veri kalıcılığını açıkça **yönetmez**: verinin **yedeklenmesi**, replike edilmesi, doğru donanımda tutulması, bozulmaması sizin (kullanıcı veya yönetici olarak) sorumluluğunuzdadır. PVC ve volume'ler **yedek değildir**: o depolama kaybolursa veri de onunla gider.

## Üç bileşen: PV, PVC ve StorageClass

![Depolama katmanları: container mountPath → pod volume → PVC → PV → StorageClass / fiziksel depolama](../assets/diagrams/depolama-katmanlari.svg "Özel diyagram")

### PersistentVolume (PV)

**PersistentVolume**, RAM veya CPU gibi veri saklamak için kullanılan bir **cluster kaynağıdır**: gerçek depolamanın kendisini temsil eder. Diğer bileşenler gibi YAML ile oluşturulur; `spec`'te ne kadar depolama oluşturulacağı gibi parametreler tanımlanır.

PV yalnızca **soyut bir bileşendir**; depolamayı gerçek fiziksel bir kaynaktan almalıdır: cluster node'larındaki yerel disk, cluster dışındaki NFS sunucuları, AWS block storage veya Google Cloud gibi bulut depolama… Bu **depolama backend'ini** kim yapılandırır, cluster'a kim sunar? İşin zor kısmı burası: Kubernetes gerçek depolamanızla **ilgilenmez**. Size PV bileşenini, yönetmeniz gereken gerçek depolamaya bir **arayüz** olarak verir. Depolamayı cluster'a takılan **harici bir eklenti** gibi düşünün: bir uygulama yerel diski, diğeri NFS'i, bir başkası bulutu kullanabilir; bir uygulama birden fazlasını aynı anda kullanabilir.

```yaml
# NFS backend'li PV
apiVersion: v1
kind: PersistentVolume
metadata:
  name: pv-name
spec:
  capacity:
    storage: 5Gi
  volumeMode: Filesystem
  accessModes:
    - ReadWriteOnce
  persistentVolumeReclaimPolicy: Recycle
  storageClassName: slow
  mountOptions:
    - hard
    - nfsvers=4.0
  nfs:                       # depolama backend'i ve parametreleri
    path: /dir/path/on/nfs/server
    server: nfs-server-ip-address
```

```yaml
# Yerel (local) PV: node'un kendisinde; ek olarak nodeAffinity içerir
apiVersion: v1
kind: PersistentVolume
metadata:
  name: example-pv
spec:
  capacity:
    storage: 100Gi
  volumeMode: Filesystem
  accessModes:
  - ReadWriteOnce
  persistentVolumeReclaimPolicy: Delete
  storageClassName: local-storage
  local:
    path: /mnt/disks/ssd1
  nodeAffinity:
    required:
      nodeSelectorTerms:
      - matchExpressions:
        - key: kubernetes.io/hostname
          operator: In
          values:
          - example-node
```

Depolama türüne göre `spec`'teki bazı alanlar farklıdır (Google Cloud için `gcePersistentDisk` vb.). Hepsini ezberlemeniz gerekmez; resmî dokümantasyonda Kubernetes'in desteklediği **25'ten fazla** depolama backend'inin tam listesi vardır.

!!! note "PV'ler namespace'e ait değildir"
    Pod'lar ve Service'lerin aksine **PersistentVolume'ler hiçbir namespace'te değildir**; tüm cluster'a, tüm namespace'lere açıktır.

#### Yerel ve uzak volume türleri

Her iki kategorinin de kendi kullanım senaryosu vardır. Ancak **yerel volume'ler**, veritabanı kalıcılığının başta saydığımız 2. ve 3. gereksinimlerini ihlal eder: belirli bir node'a bağlıdırlar ve cluster çökmesinden sağ çıkmazlar. Bu yüzden **veritabanı kalıcılığı için neredeyse her zaman uzak depolama** kullanmalısınız.

### Kim, ne zaman? Admin ve kullanıcı rolleri

PV'ler CPU/RAM gibi kaynaklardır; onları kullanan pod oluşturulduğunda **cluster'da zaten hazır olmalıdırlar**. Kubernetes'te iki ana rol vardır:

| Rol | Kim? | Depolamadaki görevi |
|---|---|---|
| **Kubernetes administrator** | Sistem yöneticileri, DevOps mühendisleri | Cluster'ı kurar, bakımını yapar, yeterli kaynak olduğundan emin olur. Gerçek depolamayı (NFS sunucusu, bulut depolama) hazırlar ve geliştirici ekibin ihtiyaçlarına göre bu backend'lerden **PV** bileşenlerini oluşturur. |
| **Kubernetes user** | Uygulamayı geliştiren ve doğrudan ya da CI pipeline'ı ile dağıtan geliştirici/DevOps ekipleri | Uygulamanın YAML'ında o PV'leri kullanmak için depolamayı **talep eder (claim)**: **PVC**. |

### PersistentVolumeClaim (PVC)

**PersistentVolumeClaim**, depolama için bir **taleptir**: belirli bir boyut/kapasite ve erişim türü (salt okunur mu, okuma-yazma mı) gibi özellikler ister. Bu talebi karşılayan PV uygulama için kullanılır ve claim'e **bağlanır (bound)**. Claim uygulamanın neye ihtiyaç duyduğunu söyler; her cluster bunu nasıl sağlayacağına kendisi karar verir.

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: mongo-data
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 1Gi     # bir gibibyte: bir milyar bayttan biraz fazla
```

Ardından claim'i pod yapılandırmasında kullanırsınız:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: mypod
spec:
  containers:
  - name: myfrontend
    image: nginx
    volumeMounts:
    - mountPath: "/var/www/html"
      name: mypd
  volumes:
  - name: mypd
    persistentVolumeClaim:
      claimName: mongo-data
```

Soyutlama seviyeleri adım adım:

1. Pod, depolamaya **claim'i bir volume olarak** kullanarak erişir.
2. Claim, cluster'da kendisini karşılayan bir **PV** arar.
3. PV, depolamayı oluşturduğu **gerçek depolama backend'ine** sahiptir.
4. Volume pod'a, sonra pod içindeki container'a (bir veya daha fazlasına) bağlanır. Pod ölüp yenisi geldiğinde yeni pod aynı depolamaya erişir ve önceki container'ların yaptığı tüm değişiklikleri görür.

!!! warning "Namespace kuralı"
    **Claim'ler, onları kullanan pod ile aynı namespace'te olmalıdır**; PV'ler ise namespace'e ait değildir.

Alta3'ün benzetmesi: **PVC anahtardır, PV dolaptır (locker).** İkisi birbirine bağlıdır ve tek eşli bir ilişkidir: **bir PVC bir PV'ye bağlanır**; birden çok PVC aynı PV'ye bağlanmaz. Ama aynı PVC birden çok pod/container'a bağlanabilir: örneğin aynı Deployment'ın özdeş pod'ları aynı depolamaya erişebilir (erişim modunun izin verdiği ölçüde).

![MongoDB pod'unun şablonu bir disk adı vermez; mongo-data adlı PVC'yi adlandırır. Cluster bu claim'i bir PV ile karşılar ve volume /data/db'ye bağlanır.](../assets/frames/v2-pvc-pv-mount.jpg "Kaynak: Video 2 — Anton Putra, “Kubernetes Explained for Beginners”, 11:35")

Küçük bir yerel cluster'da PV, node üzerinde **otomatik oluşturulan bir klasör** olabilir; bir bulutta genellikle sağlayıcının disklerinden biridir. **Claim ve volume'ü herhangi bir pod'dan bağımsız olarak var olur**: MongoDB pod'u değiştirildiğinde ikisi de (içindeki kayıtla birlikte) kalır.

#### Neden bu kadar soyutlama?

"Admin PV oluşturuyor, kullanıcı claim yapıyor, claim pod'da kullanılıyor… Hepsini tek bir bileşende yapılandıramaz mıyım?" Bu ayrımın faydası şudur: uygulamasını dağıtmak isteyen bir geliştirici olarak **gerçek depolamanın nerede olduğu umurunuzda değildir**. Verinin GlusterFS'te mi, AWS EBS'te mi, yerel diskte mi yaşadığı fark etmez; güvenle saklandığı sürece. "Elasticsearch için 50 GB, uygulamam için 10 GB istiyorum" dersiniz, o kadar. Depolamayı kurmakla uğraşmak istemezsiniz; PVC ile talep eder, cluster'da kaynakların zaten olduğunu varsayarsınız.

#### Erişim modları

| Mod | Anlamı |
|---|---|
| `ReadWriteOnce` (RWO) | Volume aynı anda **tek bir node** tarafından okuma-yazma olarak bağlanabilir. Bu tür basit depolamalar için en yaygın mod. |
| `ReadOnlyMany` (ROX) | Birçok node tarafından salt okunur bağlanabilir. |
| `ReadWriteMany` (RWX) | Birçok node tarafından okuma-yazma bağlanabilir (NFS gibi backend'ler). |

### StorageClass

Yüzlerce uygulamanın olduğu, her gün bir şeylerin dağıtıldığı bir cluster düşünün. Geliştiriciler, dağıtmadan önce adminlerden PV istemek zorunda kalır; adminler de bulut veya depolama sağlayıcısından elle depolama talep edip yüzlerce PV'yi elle oluşturur. Bu sıkıcı, zaman alıcı ve çabucak dağınık hâle gelir.

Bu süreci verimli kılan üçüncü bileşen **StorageClass**'tır: bir PVC talep ettiğinde **PV'leri dinamik olarak oluşturur (provision eder)**. Kubernetes depolamaya karşı **agnostiktir** ("team AWS, team Azure, ne isterseniz"): ona neye ihtiyaç duyduğunu StorageClass ile **öğretirsiniz**; StorageClass bir kez cluster'ın "DNA'sına" girdikten sonra pod'larınız için depolama parçaları ayırabilirsiniz.

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: storage-class-name
provisioner: kubernetes.io/aws-ebs    # hangi provisioner kullanılacak
parameters:                           # istenen depolamanın özellikleri
  type: io1
  iopsPerGB: "10"
  fsType: ext4
```

- **`provisioner`** en önemli alandır: Kubernetes'e belirli bir depolama platformu veya bulut sağlayıcısı için hangi provisioner'ı kullanacağını söyler. `kubernetes.io/` önekli olanlar **dahili** provisioner'lardır; diğer depolama türleri için **harici** provisioner'ları bulup kullanmanız gerekir.
- **`parameters`**: disk türü gibi depolama özellikleri.

PVC'de `storageClassName` alanıyla hangi StorageClass'ın kullanılacağı belirtilir:

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: mypvc
spec:
  accessModes:
  - ReadWriteOnce
  resources:
    requests:
      storage: 100Gi
  storageClassName: storage-class-name
```

Akış: Pod, PVC üzerinden depolama talep eder → PVC bunu StorageClass'tan ister → StorageClass, provisioner'ı kullanarak gerçek backend'den talebi karşılayan bir **PV oluşturur**.

![Alta3'ün anlatımı: StorageClass cluster'a AWS/Azure depolamasını nasıl oluşturacağını öğretir; PV depolamadan ayrılmış 3 GB'lık bir parçayı, PVC (anahtar) bu parçaya erişimi temsil eder ve pod'a volume olarak bağlanır.](../assets/frames/v3-storage-akisi.jpg "Kaynak: Video 3 — Alta3 Research, “Kubernetes Zero to Hero”, 2:00:30")

Zinciri sondan başa okuyalım: **mount path** volume'e bağlı → **volume** PVC'yi temsil eder → **PVC** PV'ye bağlı → **PV** depolama alanından ayrılmış soyut bir parçadır → depolama alanını Kubernetes **StorageClass** sayesinde tanır. Hangi tür depolamayı kullanırsanız kullanın, her şey bu üçlüye iner: **StorageClass, PersistentVolume, PersistentVolumeClaim**.

## Özel volume türleri: ConfigMap ve Secret

Ayrıca anılması gereken iki volume türü vardır: **ConfigMap** ve **Secret**. İkisi de yerel volume'lerdir ama diğerlerinin aksine PV ve PVC ile oluşturulmaz; Kubernetes tarafından yönetilen **kendi bileşenleridir**. Prometheus pod'unuz veya Mosquitto gibi bir mesaj aracısı için bir yapılandırma dosyasına ya da uygulamanıza bağlanacak bir sertifika dosyasına ihtiyacınız olduğunda, ConfigMap veya Secret oluşturup pod'unuza ve container'ınıza PVC ile aynı şekilde bağlarsınız ([Bölüm 11](11-configmap-secret.html)).

## Bir pod'da birden çok volume

Bir pod aynı anda **farklı türlerde birden çok volume** kullanabilir. Bir Elasticsearch pod'u düşünün: ConfigMap ile bağlanan bir yapılandırma dosyasına, Secret ile bağlanan bir istemci sertifikasına ve AWS Elastic Block Storage destekli bir veritabanı depolamasına ihtiyaç duyuyor:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: elastic
spec:
  containers:
  - name: elastic
    image: elastic:latest
    volumeMounts:
    - name: es-persistent-storage
      mountPath: /var/lib/data
    - name: es-secret-dir
      mountPath: /var/lib/secret
    - name: es-config-dir
      mountPath: /var/lib/config
  volumes:
  - name: es-persistent-storage
    persistentVolumeClaim:
      claimName: es-pv-claim
  - name: es-secret-dir
    secret:
      secretName: es-secret
  - name: es-config-dir
    configMap:
      name: es-config-map
```

## Uygulamalı demo: hostPath ile kalıcılığı kanıtlamak

Hiçbir bulut sağlayıcıyı kayırmamak için çok sade ama tamamen temel bir demo: **manual** StorageClass ile bir node seçip onun diskinden bir parçayı PV olarak kullanacağız; PVC ile bağlayıp pod'a mount edeceğiz ve pod'u **bilerek node1'e** yerleştireceğiz. Pod'un `/data`'ya yazdığı dosyanın fiziksel olarak node1'de olduğunu göreceğiz.

Üç manifest aynı dosyada (`---` ile ayrılmış):

```yaml
apiVersion: v1
kind: PersistentVolume
metadata:
  name: nginx-pv
spec:
  storageClassName: manual   # önceden var olmalı; çoğu StorageClass manifesti satıcıdan bulunur
  capacity:
    storage: 2Gi             # PV'nin boyutu
  accessModes:
    - ReadWriteOnce          # aynı anda tek node okuma-yazma bağlayabilir
  hostPath:
    path: /mnt/data          # node üzerinde depolamanın alınacağı dizin
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: nginx-pvc
spec:
  storageClassName: manual   # PV ile eşleşmesi için yeterli: aynı StorageClass
  accessModes:
    - ReadWriteOnce          # aynı erişim modu
  resources:
    requests:
      storage: 1Gi
---
apiVersion: v1
kind: Pod
metadata:
  name: nginx-pv-pod
spec:
  volumes:
  - name: nginx-pv-storage          # (1) PVC'yi pod'a volume olarak ekle
    persistentVolumeClaim:
      claimName: nginx-pvc
  containers:
  - name: nginx
    image: nginx
    volumeMounts:
    - name: nginx-pv-storage        # (2) volume'ü container'a bağla
      mountPath: /data
  nodeSelector:                     # spec altında, "containers" ile aynı hizada!
    kubernetes.io/hostname: node1   # pod'u node1'e zorla
```

!!! note "Pod'u belirli bir node'a zorlamak"
    `nodeSelector`, pod'ları belirli node'lara yerleştirmenin birkaç yolundan biridir. Gerçekten gerekmedikçe kullanmayın; normalde bu kararı scheduler'a bırakırsınız. Girintisi `spec` altında, `containers` ile aynı hizada olmalıdır.

```bash
kubectl apply -f storage-demo.yaml
kubectl get pv,pvc
# NAME        CAPACITY  ACCESS MODES  STATUS  CLAIM               STORAGECLASS
# nginx-pv    2Gi       RWO           Bound   default/nginx-pvc   manual
# NAME        STATUS  VOLUME    CAPACITY  ACCESS MODES  STORAGECLASS
# nginx-pvc   Bound   nginx-pv  2Gi       RWO           manual
```

PVC ve PV birbirine **Bound** oldu. İlginç bir ayrıntı: claim 1 Gi istemişti ama kapasitesi **2 Gi** görünüyor. Çünkü PV 2 Gi idi ve birebir bağlandığı için fazladan alan boşa harcanmaz; claim otomatik olarak PV'nin boyutunu alır.

```bash
kubectl exec -it nginx-pv-pod -- sh -c 'echo "Help! I am trapped in a file" > /data/proof.txt'
kubectl delete pod nginx-pv-pod       # pod'u öldür
kubectl apply -f storage-demo.yaml    # yeniden oluştur
kubectl exec -it nginx-pv-pod -- cat /data/proof.txt    # dosya hâlâ orada!
ssh node1 'cat /mnt/data/proof.txt'   # ve fiziksel olarak node1'in hostPath dizininde
```

`/data` dizininin var olması volume mount'un çalıştığını gösterir. Pod silinip yeniden oluşturulduktan sonra `proof.txt` hâlâ oradadır ve node1'e SSH yaptığınızda PV'nin `hostPath`'inde aynı dosyayı bulursunuz: veri, container dışında bir yerde kalıcıdır. Çok ilkel bir depolama biçimi olsa da hangi depolamayı kullanırsanız kullanın mantık aynıdır.
