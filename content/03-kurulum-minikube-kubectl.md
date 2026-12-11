# Yerel Kurulum: minikube ve kubectl

Kubernetes'i öğrenmek için gerçek bir üretim cluster'ına ihtiyacınız yok. Bu bölümde dizüstü bilgisayarınızda tek node'lu bir cluster kurup kubectl'i ona bağlayacağız.

<!--TOC-->

## Üretim cluster'ı ile yerel cluster farkı

Üretimde bir cluster tipik olarak **en az iki control plane node** ve birden çok worker node'dan oluşur; her node ayrı bir sanal veya fiziksel makinedir. Yerel ortamınızda yeni bir uygulamayı veya bileşeni hızlıca denemek istediğinizde böyle bir kurulum zor, hatta bellek ve CPU yetersizliğinden imkânsız olabilir.

Bu kullanım senaryosu için **minikube** adlı açık kaynak araç vardır.

## minikube nedir?

**minikube**, control plane süreçlerinin ve worker süreçlerinin **aynı tek node** üzerinde çalıştığı bir cluster'dır.

- Bu node'da container runtime (Docker) **önceden kuruludur**; bilgisayarınızda Docker yüklü olmasa bile pod'ları ve container'ları çalıştırabilirsiniz.
- Dizüstü bilgisayarınızda bir **VirtualBox** veya başka bir **hypervisor** içinde (ya da bir Docker container'ı olarak) çalışır.

Özetle: minikube, yerel ortamınızda Kubernetes'i test etmek için kullanabileceğiniz, bilgisayarınızda bir sanal makinede çalışan **tek node'lu bir Kubernetes cluster'ıdır**.

```mermaid
flowchart LR
  subgraph Laptop["Dizüstü bilgisayarınız"]
    KC["kubectl<br/>(CLI)"]
    subgraph VM["minikube VM / container"]
      direction TB
      CP["Control plane süreçleri<br/>API server · etcd · scheduler · controller manager"]
      WK["Worker süreçleri<br/>kubelet · kube-proxy · container runtime"]
      P1((pod)); P2((pod))
      WK --> P1 & P2
    end
  end
  KC -- "kubeconfig ile<br/>API isteği" --> CP
  CP --> WK
```

## kubectl ile minikube'ün ilişkisi

Yerel node hazır olduğunda, üzerinde pod ve diğer bileşenleri oluşturmak için bir araca ihtiyacınız var: **kubectl**. minikube hem control plane hem worker süreçlerini çalıştırdığından, cluster'ın ana giriş noktası olan **API server** da onun içindedir. kubectl komutlarını API server'a gönderir; minikube node'undaki worker süreçleri de pod'ları oluşturma, yok etme, service oluşturma gibi işleri fiilen gerçekleştirir.

!!! note
    minikube'ü genellikle yalnızca cluster'ı **başlatmak ve silmek** için kullanırsınız; yapılandırma ve geri kalan her şey **kubectl** ile yapılır.

## Kurulum (macOS örneği)

minikube bir sanallaştırma katmanına ihtiyaç duyduğu için önce bir hypervisor gerekir (VirtualBox, HyperKit vb.). Videodaki örnekte macOS (Mojave) üzerinde Homebrew kullanılıyor:

```bash
brew update
brew install hyperkit      # hypervisor
brew install minikube      # kubectl'i (kubernetes-cli) bağımlılık olarak otomatik kurar
```

minikube, kubectl'i bağımlılık olarak getirdiği için ayrıca kurmanız gerekmez. Diğer işletim sistemleri için resmî kurulum rehberlerini izleyin (kubectl: `https://kubernetes.io/docs/tasks/tools/install-kubectl/`).

Kurulumu doğrulayın:

```bash
kubectl          # komut listesini göstermeli
minikube         # minikube komutlarını göstermeli
```

## Cluster'ı başlatmak

```bash
# Videodaki sürüm: hangi hypervisor'ın kullanılacağı belirtilir
minikube start --vm-driver=hyperkit

# Güncel minikube sürümlerinde aynı seçenek --driver adını taşır, ör.:
minikube start --driver=docker
```

İlk çalıştırmada bazı bileşenler indirildiği için biraz zaman alabilir. Sonunda `kubectl is now configured to use "minikube"` mesajını görürsünüz: minikube cluster'ı kuruldu ve kubectl ona bağlandı (kubeconfig otomatik güncellendi).

```bash
kubectl get nodes      # minikube node'u Ready, rolü control-plane/master
minikube status        # host, kubelet, apiserver çalışıyor mu?
kubectl version        # client ve server sürümleri
```

`kubectl get nodes` çıktısında tek bir node görürsünüz ve bu node control plane (master) rolünü taşır, çünkü control plane süreçlerini de çalıştırmak zorundadır. `minikube status`, pod'ları container runtime ile çalıştıran **kubelet** dâhil her şeyin çalıştığını gösterir. `kubectl version` çıktısında **hem client hem server sürümünü** görüyorsanız minikube doğru kurulmuştur (videoda Kubernetes 1.17 kullanılıyor; siz güncel bir sürüm göreceksiniz).

## Faydalı minikube komutları

| Komut | Ne işe yarar |
|---|---|
| `minikube start` / `minikube stop` / `minikube delete` | Cluster'ı başlatır / durdurur / tamamen siler |
| `minikube status` | Bileşenlerin durumunu gösterir |
| `minikube service <service-adı>` | Bir LoadBalancer/NodePort service'e dış erişim URL'si atar ve tarayıcıda açar ([Uygulamalı Proje](18-uygulamali-proje.html)) |
| `minikube addons enable ingress` | NGINX Ingress controller'ı kurar ([Ingress](15-ingress.html)) |
| `minikube addons enable metrics-server` | `kubectl top` için metrikleri toplar ([Kaynak Yönetimi](09-kaynak-yonetimi.html)) |
| `minikube dashboard` | Kubernetes Dashboard'u açar (minikube'te `kubernetes-dashboard` namespace'inde gelir) |

!!! tip "Sınava hazırlananlar için"
    CKA/CKAD sınav ortamında **tmux** kuruludur; örneğin bir terminalde `kubectl port-forward` çalışırken ekranı bölüp diğer panelde `curl` yapabilirsiniz. Ayrıca imperative komutlar (`kubectl run`, `kubectl create ...`) sınavda nesne oluşturmanın en hızlı yoludur.
