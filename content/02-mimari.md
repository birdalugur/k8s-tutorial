# Kubernetes Mimarisi

Bu bölümde bir Kubernetes cluster'ının nasıl organize edildiğini, hangi bileşenin ne iş yaptığını ve `kubectl apply` dediğinizde perde arkasında neler olduğunu adım adım göreceğiz. Bileşenlerin nasıl birlikte çalıştığını anlamak, ileride sorun giderirken (troubleshooting) size en çok yardımcı olacak bilgidir.

<!--TOC-->

## Cluster, node ve pod

- **Node**: Cluster'daki bir makinedir; fiziksel bir sunucu veya bir virtual machine olabilir.
- **Cluster**: Bir araya getirilmiş node'ların oluşturduğu bütündür. Bir cluster aslında bir **kaynak havuzudur** (CPU, RAM, depolama): her node eklediğinizde pod'lar için kullanılabilecek toplam kaynak artar. Node'lar farklı boyutlarda olabilir; büyük bir node üç pod alabilirken küçük bir node yalnızca bir pod sığdırabilir.
- **Pod**: Bir veya daha fazla container'ı saran Kubernetes nesnesidir. **Kubernetes container'ları değil, pod'ları yönetir.** Container'ı pod ile tek bir paket hâline getirmek kontrolü kolaylaştırır.

Node'ların iki rolü vardır:

| Rol | Diğer adları | Görevi |
|---|---|---|
| **Worker node** | node, "slave" (eski terim) | Uygulama pod'larınızı çalıştırır; asıl işi yapan makinelerdir. |
| **Control plane node** | master node, controller node | Cluster'ı ayakta tutmak için gereken tüm araçların merkezidir; cluster durumunu ve worker node'ları yönetir. |

![İki tür node: pod'ları çalıştıran worker node'lar (yeşil) ve cluster'ı yöneten controller node (mor). Hepsi birlikte cluster'ı oluşturur.](../assets/frames/v3-cluster-nodes.jpg "Kaynak: Video 3 — Alta3 Research, “Kubernetes Zero to Hero”, 06:30")

!!! warning "Control plane node'una iş yükü koymayın"
    Genel kural olarak uygulama pod'larınızı control plane node'una yerleştirmezsiniz. Control plane meşguldür; kaynaklarına cluster'ı yönetmek için ihtiyaç duyar. Tek makinelik küçük bir cluster'da (ör. minikube) ise **tek node her iki rolü birden** üstlenir.

![Kubernetes cluster mimarisi: control plane bileşenleri, worker node bileşenleri ve kubectl](../assets/diagrams/cluster-mimarisi.svg "Özel diyagram")

## Worker node bileşenleri

Her worker node'da pod'ları zamanlamak ve yönetmek için **üç süreç** kurulu olmalıdır:

### 1. Container runtime

Pod'ların içinde container'lar çalıştığı için her node'da bir **container runtime** bulunmalıdır: **containerd**, CRI-O ya da (geçmişte) Docker gibi. Kubernetes, kubelet ile runtime arasındaki iletişim için **CRI (Container Runtime Interface)** adlı bir arayüz kullanır.

!!! question "Docker mı, Kubernetes mi?"
    Bu bir "ya o ya bu" sorusu değildir. Kubernetes kullanıyorsanız zaten Docker, containerd veya benzeri bir runtime kullanıyorsunuz demektir. Pod'ların içindeki container'ları **Kubernetes inşa etmez**; her node'da kurulu olan container runtime inşa eder. `docker run` veya `podman run` gibi komutlar hâlâ çalışır — sadece onları **siz değil, kubelet** çalıştırır. Dolayısıyla container'ların bildiğiniz yaşam döngüsü Kubernetes'te de aynen geçerlidir: bir **image**'a (container'ın nasıl kurulacağını anlatan salt okunur şablon; başka bir image'ı temel alabilir veya hazır olabilir) ihtiyaç vardır ve image'lar bir **registry**'den (Kubernetes'in dışında bir depo) gelir.

![Container runtime: kubelet, runtime'a CRI üzerinden container oluşturma komutları gönderir; image'lar registry'den gelir.](../assets/frames/v3-container-runtime.jpg "Kaynak: Video 3 — Alta3 Research, “Kubernetes Zero to Hero”, 14:30")

Kubernetes'in pod adlı bir soyutlama katmanı kullanmasının bir nedeni de budur: container teknolojisini soyutlayarak runtime'ı değiştirebilmenizi sağlar ve sizi doğrudan Docker veya başka bir teknolojiyle çalışmaktan kurtarır — siz yalnızca Kubernetes katmanıyla etkileşirsiniz.

### 2. kubelet

**kubelet**, her node'da çalışan ve o node'un pod'larını yöneten Kubernetes programıdır. Bir anlamda node'un **gözü ve kulağıdır**:

- Hem container runtime ile hem de makinenin kendisiyle arayüz kurar.
- Yapılandırmayı alır, pod'u ve içindeki container'ı başlatır; node'un CPU, RAM ve depolama kaynaklarını container'a atar.
- Container'ların doğru şekilde başlatılmasından, durdurulmasından ve yeniden başlatılmasından sorumludur.
- Control plane'den gelen her talimatı kubelet alır. Bir node'da kubelet sorun yaşarsa o node başı dertte demektir; çünkü kubelet, node'un cluster'ın geri kalanıyla **tek bağlantısıdır**.
- Pod'un durumunu sürekli olarak API server'a raporlar.

!!! note
    Bazı diyagramlar aksini gösterse de **kubelet control plane node'larında da çalışır.**

### 3. kube-proxy

**kube-proxy** de her node'da çalışır ve **service**'lere gelen istekleri pod'lara yönlendirir. Akıllı bir yönlendirme mantığı vardır: örneğin uygulamanızın bir replikası veritabanına istek yaptığında, kube-proxy isteği rastgele bir veritabanı replikasına göndermek yerine mümkünse **aynı node'daki** replikaya iletebilir ve böylece istekleri başka makineye göndermenin ağ yükünden kaçınılır. kube-proxy'nin service yönlendirmesindeki rolünü [Service bölümünde](14-service.html) ayrıntılı göreceğiz.

**Özet:** Her worker node'da iki Kubernetes süreci — **kubelet** ve **kube-proxy** — ile bağımsız bir **container runtime** kurulu olmalıdır.

## Control plane bileşenleri

Peki cluster ile nasıl etkileşirsiniz? Yeni bir pod'un hangi node'a gideceğine kim karar verir? Bir replika ölünce kim fark edip yeniden başlatır? Yeni bir sunucu cluster'a nasıl katılır? Bütün bu yönetim süreçleri control plane'de çalışır. Her control plane node'unda **dört süreç** bulunur.

### API server

**API server**, cluster'ı değiştirmeye yönelik **her** isteğin geçtiği control plane programıdır. Kubernetes'te tüm iletişim bir **API** üzerinden yapılır.

- **Cluster gateway**: Cluster'a yapılacak her güncellemenin ve her sorgunun ilk ulaştığı yerdir. Bir UI (Kubernetes Dashboard), bir komut satırı aracı (**kubectl**) veya doğrudan Kubernetes API ile konuşabilirsiniz.
- **Gatekeeper**: Kimlik doğrulama (authentication) yapar; yalnızca doğrulanmış ve yetkili isteklerin geçmesini sağlar.
- İsteği doğrular (typo var mı, yetkiniz var mı?), her şey yolundaysa ilgili diğer süreçlere iletir.
- Deployment durumu veya cluster sağlığı gibi sorgular da API server'a yapılır.
- **etcd ile konuşan tek bileşendir.**

Tek bir giriş noktası olması güvenlik açısından da iyidir.

### etcd

**etcd**, Kubernetes için icat edilmiş bir şey değildir; Kubernetes'ten önce de vardı. Resmî tanımıyla: *"Dağıtık bir sistemin veya makine cluster'ının erişmesi gereken verileri güvenilir şekilde saklamak için güçlü tutarlılığa sahip (strongly consistent), dağıtık bir key-value store."*

- **Cluster'ın beynidir**: Kaç node var, kaç pod çalışıyor, hangi pod hangi node'da, pod'lar hata mı veriyor… Cluster'daki her değişiklik (yeni pod zamanlandı, bir pod öldü) etcd'ye yazılır.
- Scheduler hangi node'da ne kadar kaynak olduğunu, controller manager cluster durumunun değiştiğini, API server cluster sağlığını hep **etcd'deki veriler** sayesinde bilir. YAML'larınızdaki `status` bilgisi de buradan gelir.
- **Uygulama verisi etcd'de tutulmaz.** Cluster içinde çalışan bir veritabanının verisi başka bir yerde saklanır; etcd yalnızca cluster durum bilgisini tutar.

!!! danger "etcd'ye saygı gösterin"
    etcd'yi kaybetmek cluster'ınıza **lobotomi** yapmak gibidir: içinde çalışan her şeyin izini kaybedersiniz. Bu yüzden üretimde etcd güvenilir şekilde saklanmalı ve replike edilmelidir.

### Scheduler

**Scheduler**, yeni pod'ların hangi worker node'a atanacağına karar veren control plane programıdır (biraz Tetris gibi).

- Önce isteğe bakar: zamanlanacak uygulamanın ne kadar CPU ve RAM'e ihtiyacı var?
- Sonra worker node'ları gezip her birindeki kullanılabilir kaynakları kontrol eder; en az meşgul / en çok kaynağı olan node'u seçer.
- Genel olarak node'lar arasında **dengeli dağılım** hedefler; bunu yaparken sizin veya sistemin koyduğu kurallara uyar (ör. `nodeSelector`).

!!! note
    Scheduler yalnızca **karar verir**. Pod'u ve container'ı fiilen başlatan, o node'daki **kubelet**'tir.

### Controller manager ve controller'lar

Pod'lar herhangi bir node'da öldüğünde bunun bir şekilde fark edilip pod'ların en kısa sürede yeniden zamanlanması gerekir. **Controller manager**, cluster'ın "şerifi" gibidir: herkesin kurallara uymasını sağlar.

- **Controller**, bir döngü içinde çalışan, desired state ile çalışanı karşılaştırıp farkı kapatan Kubernetes kodudur. Yerleşik controller'lar control plane'de çalışır.
- Controller manager, cluster davranışını yöneten birçok daemon/controller'ı yönetir: namespace'ler, role-based access control (**RBAC**) ve service account'lar, pod kopyaları (**replica**'lar) gibi pek çok şeyin takibi onun işidir.
- Pod çökmesi gibi durum değişikliklerini algılar ve cluster durumunu en kısa sürede kurtarmaya çalışır: ölen pod'ların yerine yenilerinin oluşturulmasını ister; scheduler yine kaynak hesabına göre node seçer, ilgili kubelet pod'u başlatır.

!!! info "Controller'lar etcd'yi değil API server'ı izler"
    Bir controller etcd'yi doğrudan okumaz; **API server'ı izler (watch)**. "İki istendi, bir çalışıyor" gördüğünde API server'dan ikinci bir pod ister.

### kubectl ve kubeconfig

**kubectl**, Kubernetes'in komut satırı aracıdır (Kubernetes her şeyin başına "kube" koymayı sever; "kube control" diye de okunur). Kişisel iş istasyonunuza — dizüstü bilgisayarınıza — kurulur (Ubuntu, Homebrew, MacPorts, PowerShell, Chocolatey, Red Hat…) ve buradan cluster'a erişirsiniz. Tüm kubectl istekleri control plane'deki **API server** tarafından karşılanır. kubectl, üç istemci (UI, API, CLI) arasında en güçlü olanıdır: Kubernetes'te yapmak istediğiniz hemen her şeyi onunla yapabilirsiniz. Ayrıca yalnızca yerel cluster'lar için değil, **bulut veya hibrit her tür cluster** için kullanılan araçtır.

kubectl'i kuran herkes dünyadaki her cluster ile konuşamaz; kubectl'in buna **yapılandırılmış** olması gerekir. Bu yapılandırma **kubeconfig** dosyasında (genellikle `~/.kube/config`) bulunur ve şunları içerir:

- Cluster'ın konumu (API server adresi) ve sertifika otoritesi,
- Kimliğinizi doğrulamanızı sağlayan sertifika ve anahtar dosyalarının konumu,
- **Context**'ler (hangi kullanıcıyla hangi cluster'a ve varsayılan olarak hangi namespace'e bağlanılacağı).

![kubectl, kubeconfig dosyası sayesinde cluster'ı bulur ve controller node'daki API server ile konuşur; API server etcd ve kubelet'lerle iletişim kurar.](../assets/frames/v3-kubectl-kubeconfig.jpg "Kaynak: Video 3 — Alta3 Research, “Kubernetes Zero to Hero”, 08:30")

```yaml
# Örnek bir kubeconfig dosyasının iskeleti
apiVersion: v1
kind: Config
clusters:
- cluster:
    certificate-authority: fake-ca-file
    server: https://1.2.3.4
  name: development
contexts:
- context:
    cluster: development
    namespace: frontend
    user: developer
  name: dev-frontend
current-context: dev-frontend
users:
- name: developer
  user:
    client-certificate: fake-cert-file
    client-key: fake-key-file
```

Bu kurulum yoksa kubectl asla çalışmaz.

## Bir pod'un doğuşu: istek yaşam döngüsü

Şimdi tüm parçaları birleştirip `kubectl` ile bir pod oluşturduğumuzda neler olduğuna bakalım. İki videonun anlatımını birleştiriyoruz: Alta3'ün adım adım HTTP akışı ve Anton Putra'nın "iki istendi, bir çalışıyor" animasyonu.

![Pod oluşturma sırası: kubectl → API server → etcd → scheduler → kubelet → containerd; her adımda durum etcd'ye yazılır.](../assets/frames/v3-pod-olusturma-sirasi.jpg "Kaynak: Video 3 — Alta3 Research, “Kubernetes Zero to Hero”, 16:05")

```mermaid
sequenceDiagram
    autonumber
    participant K as kubectl
    participant A as API server
    participant E as etcd
    participant S as scheduler
    participant L as kubelet (worker-2)
    participant R as container runtime
    K->>A: create Pod (manifest)
    A->>A: Doğrulama (typo? yetki?)
    A->>E: write (yeni pod planı)
    E-->>A: 200 OK
    A-->>K: 200 — "pod created" (henüz çalışmıyor!)
    S->>A: watch: yeni, node'u olmayan pod
    S->>S: Kaynakları değerlendir, node seç
    S->>A: bind Pod → worker-2
    A->>E: write (pod worker-2'de)
    E-->>A: 200 OK
    L->>A: watch: bana atanmış pod
    L->>R: container'ı başlat (image'dan)
    R-->>L: container çalışıyor
    L->>A: Pod status update
    A->>E: write (status)
    E-->>A: 200 OK
```

Adım adım:

1. Desired state'imizi bir dosyaya (**manifest**) yazar ve `kubectl apply` ile göndeririz.
2. İstek **API server**'a ulaşır. API server isteği kontrol eder (yazım hatası, yetki) ve reddetmezse desired state'i **etcd**'ye kaydeder. etcd "200" (HTTP dilinde "tamam") döner; API server da komut satırınıza "tamam, oluşturacağız" yanıtını verir. **Ama pod henüz yaratılmadı.**
3. Bir **controller** (ör. ReplicaSet controller) API server'ı izler; "iki istendi, bir çalışıyor" görür ve API server'dan ikinci bir pod ister. Bu pod'un henüz bir node'u yoktur.
4. Manifest pod'un nereye gideceğini açıkça belirtmediyse **scheduler** karar verir: diyelim ki *worker node 2*. Karar API server'a bildirilir, API server bunu etcd'ye yazar.
5. Seçilen node'un **kubelet**'i yeni pod'u görür; **container runtime**'a uygulama image'ımızdan bir container başlatmasını söyler (`docker run`, `ctr`… hangi komutsa). Önce **pod** oluşturulur, container **onun içinde** ikinci olarak oluşturulur — tavuk-yumurta sorusu yoktur.
6. kubelet; container inşa edilirken, tamamlandığında, hata veya durma durumuna geçtiğinde **durum güncellemelerini sürekli API server'a** iletir, API server da bunları etcd'ye kaydeder. Sonuç: "iki istendi, iki çalışıyor."

![Anton Putra'nın animasyonunda aynı akış: kubectl apply → API server → etcd'de "webapp: 2 wanted"; controller ve scheduler devreye girer, seçilen node'un kubelet'i pod'u başlatır.](../assets/frames/v2-control-plane-akisi.jpg "Kaynak: Video 2 — Anton Putra, “Kubernetes Explained for Beginners”, 04:35")

## Cluster ağı, DNS ve trafik yolu

- Her pod'un ağ adresi bir **IP adresidir** (container'ın değil, pod'un). Bu IP'ler cluster içi, dahili adreslerdir; Kubernetes kutudan çıktığı gibi bir **sanal ağ** sunar ve bu **cluster network** farklı node'lardaki pod'ları birbirine bağlar. (Ağı bu şekilde kuran eklentilere **CNI** eklentileri denir; örneğin Alta3'ün demo cluster'ında ağı Calico pod'ları sağlar.)
- **Cluster DNS**, cluster içinde isimleri IP adreslerine çevirir.
- Bir kullanıcı uygulamadan bir kayıt sorguladığında tarayıcısı bir uygulama pod'una ulaşır, o pod da kaydı MongoDB'den okur. **Bu istek asla API server'dan geçmez.** Control plane neyin çalışacağına karar verir; uygulamanın trafiğini **taşımaz**.

## Üretim ortamında cluster kurulumu

- Control plane süreçleri — özellikle **etcd** — cluster'ın çalışması için hayati olduğundan üretim cluster'ları genellikle **birden çok control plane node**'undan oluşur. Her biri kendi süreçlerini çalıştırır; **API server load balance** edilir, **etcd** tüm control plane node'ları üzerinde **dağıtık bir depolama** oluşturur.
- Küçük bir üretim cluster'ına gerçekçi bir örnek: **2 control plane + 3 worker node**.

![Üretim cluster kurulumu: iki master (control plane) node'unda API server, scheduler, controller manager ve etcd; dört worker node'unda container runtime ve kubelet ile pod'lar. Bunu yerel makinede test etmek zordur; bu yüzden minikube kullanılır (Bölüm 3).](../assets/frames/v4-production-cluster.jpg "Kaynak: Video 4 — TechWorld with Nana, “Kubernetes Tutorial for Beginners”, 35:30")

- Donanım ihtiyaçları farklıdır: control plane süreçleri daha **önemli** ama iş yükleri daha **az** olduğu için daha az CPU/RAM/depolama gerekir; worker node'lar pod'ları çalıştırdığı için daha fazla kaynağa ihtiyaç duyar.
- Cluster'ı büyütmek kolaydır: yeni bir control plane için çıplak bir sunucuya control plane süreçlerini kurup cluster'a eklersiniz; yeni bir worker için **container runtime, kubelet ve kube-proxy** kurup eklersiniz. Uygulamanızın karmaşıklığı ve kaynak talebi arttıkça cluster'ın gücünü bu şekilde sınırsızca artırabilirsiniz.

!!! tip "Troubleshooting ipucu"
    Bir şey çalışmadığında bu akışı hatırlayın: İstek API server'da mı reddedildi (yetki/şema hatası)? Scheduler pod'u bir node'a atayamadı mı (`Pending`, yetersiz kaynak)? kubelet image'ı çekemedi mi (`ImagePullBackOff`)? Container başlayıp çöküyor mu (`CrashLoopBackOff`)? Her biri farklı bir bileşene işaret eder.
