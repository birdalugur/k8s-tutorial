# Kaynak Yönetimi: kubectl top, Requests & Limits, ResourceQuota

Bir Kubernetes cluster'ı, birlikte ağ oluşturup tek bir bütün hâline gelen node'ların **kaynak toplamıdır**. Kubernetes paylaşılan bir ortamdır: kaynaklar oluşturulurken kimsenin adil payından fazlasını almadığından ve pod'ların "çılgınca" kaynak tüketmediğinden emin olmanız gerekir. Bunun için kaynak tüketimini sürekli izlemeli ve makul **korkuluklar (guardrails)** koymalısınız.

<!--TOC-->

## Kaynak izleme: metrics-server ve kubectl top

Kubernetes'e entegre edebileceğiniz pek çok (bazıları çok görsel) üçüncü parti araç var; ama en sade kurulumlarda bile kolayca kullanabileceğiniz araçlar da var. **`kubectl top`** bunlardan biridir. Ancak cluster'ı sıfırdan kurduysanız büyük olasılıkla şu hatayı alırsınız:

```text
error: Metrics API not available
```

Çözüm, Kubernetes'in GitHub deposunun sağladığı **metrics-server** manifestini uygulamaktır:

```bash
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
# minikube'te: minikube addons enable metrics-server
```

Bu manifest bir sürü nesne oluşturur: diğer pod'lar ve node'lar hakkında bilgi toplayan pod'lar ve bu pod'lara bunu yapma izni veren **ClusterRole**, **RoleBinding** ve **ClusterRoleBinding**'ler (ve ServiceAccount'lar). Bir süre çalışması gerekir; `metrics` APIService'i `True` (hazır) olduğunda kullanabilirsiniz:

```bash
kubectl top nodes            # node'lardaki CPU ve bellek kullanımı (yüzde olarak da)
kubectl top pods             # yalnızca mevcut namespace (get/describe gibi)
kubectl top pods -A          # tüm namespace'ler (--all-namespaces)
```

Videodaki cluster'da en çok kaynak tüketen pod'lar beklendiği gibi **Calico** pod'larıydı: node'ları birbirine bağlayan ağ katmanı. `kubectl top`, kontrolden çıkmış ve en çok kaynak tüketen pod'ları hızla bulup sorunu gidermek için harika bir araçtır.

## Requests ve limits

Pod'larınızdaki container'ların yaşamak için kaynağa ihtiyacı var; onları **aç bırakmak** istemezsiniz. Öte yandan ihtiyaçlarından fazlasını tüketen "obur" container'lar da istemezsiniz. İnce bir çizgi:

- **Requests**: Pod'unuzun (container'ınızın) **en az** bu kadar kaynağa sahip olacağını **garanti eder**. Container'lar ancak bu kadar kaynak varsa çalışır; scheduler da node seçerken bu değerlere bakar.
- **Limits**: Container'ın tüketebileceği kaynağa **sert bir üst sınır** koyar. Container'ların kontrolden çıkıp aşırı kaynak tüketmesi duyulmamış bir şey değildir.

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: demo-pod
spec:
  containers:
  - name: nginx
    image: nginx
    resources:              # container seviyesinde!
      requests:
        memory: "65Mi"      # en az 65 MiB bellek
        cpu: "250m"         # en az 250 millicore
      limits:
        memory: "130Mi"     # en fazla 130 MiB
        cpu: "500m"         # en fazla yarım çekirdek
```

!!! note "Önemli kurallar"
    - Girintiye dikkat: `resources` belirli bir **container**'a eklenir. Requests ve limits **container bazında** ayarlanır.
    - **CPU birimi Kubernetes'e özgüdür**: 1 çekirdek = **1000 millicore** (`1000m`). Millicore, CPU zamanının yalnızca bir kısmını istemenizi sağlar: tam bir çekirdek yerine "en az 250m" diyebilirsiniz.
    - **Limits, requests'ten küçük olamaz** (en az eşit olmalıdır); aksi hâlde hata alırsınız.

## ResourceQuota: namespace bazında sınır

Requests ve limits ile container'larınızı sınırlandırsanız bile, bir noktada **namespace'inizin kullanabileceği maksimum kaynağa** ulaşırsınız. **ResourceQuota**, namespace'lere bağlanır ve kuralları koyar: "Bu namespace'teki her şeyin toplamda tüketebileceği sert sınır budur."

![ResourceQuota bir gece kulübünün kapısındaki fedai gibidir: namespace'in kotası dolduğunda yeni pod'ları "doluyuz, eve gidin" diyerek geri çevirir.](../assets/frames/v3-resourcequota.jpg "Kaynak: Video 3 — Alta3 Research, “Kubernetes Zero to Hero”, 49:30")

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: demo-quota
spec:
  hard:
    requests.cpu: "1"         # toplam 1 çekirdek
    requests.memory: 1Gi      # toplam 1 GiB
    limits.cpu: "2"
    limits.memory: 2Gi
```

Namespace'e bağlamak için `metadata.namespace` yazmak yerine komut satırında `-n` de verebilirsiniz:

```bash
kubectl create namespace demo
kubectl apply -f quota.yaml -n demo
kubectl describe resourcequota demo-quota -n demo     # Used / Hard sütunları
```

Artık bu namespace'te oluşturulan her pod bu kurallara uymak zorundadır. Bir terminalde `watch kubectl describe resourcequota -n demo` çalıştırıp diğerinde yukarıdaki `requests`/`limits` içeren pod'u `-n demo` ile oluşturursanız, quota'nın **anında** "şu kadarını zaten talep ettin" diye güncellendiğini görürsünüz.

!!! tip
    Bir namespace'te ResourceQuota `requests.*`/`limits.*` tanımlıyorsa, o namespace'teki her pod'un ilgili requests/limits değerlerini belirtmesi gerekir. Varsayılan değerleri otomatik atamak için namespace'e bağlanan başka bir nesne olan **LimitRange** kullanılabilir.

### Quota nasıl reddeder? Bir örnek

ResourceQuota çok ayrıntılı (granular) olabilir — bazen kafa karıştıracak kadar. Quota şöyle olsun: bellek **requests** toplamı en fazla **400 Mi**, bellek **limits** toplamı en fazla **500 Mi**. Her pod **100 Mi request** ve **200 Mi limit** istesin:

```mermaid
flowchart LR
  Q[["ResourceQuota (namespace: demo)<br/>requests.memory ≤ 400Mi<br/>limits.memory ≤ 500Mi"]]
  P1["Pod 1<br/>req 100 / lim 200"] -->|"toplam: req 100, lim 200 ✓"| Q
  P2["Pod 2<br/>req 100 / lim 200"] -->|"toplam: req 200, lim 400 ✓"| Q
  P3["Pod 3<br/>req 100 / lim 200"] -->|"toplam lim 600 &gt; 500 ✗"| X["REDDEDİLDİ<br/>(exceeded quota)"]
```

İkinci pod'dan sonra limit toplamı 500'ün 400'üne ulaşır. Üçüncü pod limit toplamını 500'ün üzerine çıkaracağı için **oluşturulmasına izin verilmez** — request toplamı (300) hâlâ sınırın altında olsa bile. Yani quota'nın her satırı ayrı ayrı denetlenir.
