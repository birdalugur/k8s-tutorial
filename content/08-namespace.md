# Namespace

Bir Kubernetes cluster'ında kaynakları **namespace**'ler içinde organize edebilirsiniz. Bir namespace'i, cluster'ın içindeki **sanal bir cluster** gibi düşünebilirsiniz: nesnelerin adlandırılmış bir grubudur.

<!--TOC-->

## Varsayılan namespace'ler

Bir cluster oluşturduğunuzda Kubernetes size bazı namespace'leri hazır verir:

```bash
kubectl get namespaces       # kısaltması: kubectl get ns
```

| Namespace | Ne içerir? |
|---|---|
| `kube-system` | **Sizin kullanımınız için değildir**; burada bir şey oluşturmamalı veya değiştirmemelisiniz. Sistem süreçleri, control plane'in yönetim süreçleri ve kubectl'in ihtiyaç duyduğu bileşenler buradadır. Cluster nasıl kurulduğuna bağlı olarak etcd, scheduler gibi bileşenleri burada pod olarak görebilirsiniz; ağ eklentisi (ör. Calico) pod'ları da buradadır. Bu pod'ların burada olması, iş pod'larınızı oluştururken ayağınıza dolanmamalarını sağlar; zaten adminler dışında kimsenin onlara bakmaması gerekir. |
| `kube-public` | Herkese açık verileri içerir: kimlik doğrulama olmadan bile erişilebilen, cluster bilgilerini tutan bir ConfigMap. `kubectl cluster-info` çıktısı bu bilgiden gelir. |
| `kube-node-lease` | Görece yeni bir eklenti; node'ların **heartbeat** (kalp atışı) bilgilerini tutar. Her node, kendi erişilebilirlik bilgisini içeren bir nesne alır. |
| `default` | Yeni bir namespace oluşturmadıysanız kaynakları oluşturduğunuz yer. "Varsayılan namespace" diye bir kavram değil, **namespace'in adı** gerçekten `default`'tur. |
| `kubernetes-dashboard` | Yalnızca **minikube**'e özgüdür; standart bir cluster'da bulunmaz. |

```bash
kubectl get pods                  # "No resources found in default namespace."
kubectl get pods -n kube-system   # sistem pod'ları burada!
```

Cluster'da birçok pod çalışıyor olabilir ama yanlış yere bakıyorsanız göremezsiniz.

## Namespace oluşturmak

```bash
# Imperative: komut satırından
kubectl create namespace demo
```

```yaml
# Declarative: yapılandırma dosyasıyla (tercih edilen)
apiVersion: v1
kind: Namespace
metadata:
  name: my-namespace
```

Dosyayla oluşturmak bence daha iyi bir yoldur; çünkü yapılandırma deponuzda cluster'da **hangi kaynakları oluşturduğunuzun geçmişi** de olur.

## Neden namespace kullanmalı? Kullanım senaryoları

![Senaryo 2 — çakışmalar: aynı cluster'ı kullanan iki ekip, aynı adlı (my-app) bir deployment'ı default namespace'te birbirinin üzerine yazabilir.](../assets/frames/v4-namespace-cakisma.jpg "Kaynak: Video 4 — TechWorld with Nana, “Kubernetes Tutorial for Beginners”, 1:51:30")

1. **Kaynakları gruplamak.** Her şeyi `default`'ta oluşturursanız, birden çok deployment, replika, service ve ConfigMap içeren karmaşık bir uygulamada (özellikle birden fazla kişi bir şeyler oluşturuyorsa) kısa sürede neyin nerede olduğunu göremez hâle gelirsiniz. Bunun yerine örneğin `database`, `monitoring` (Prometheus ve ihtiyaç duydukları), `elastic-stack` (Elasticsearch, Kibana…) ve `nginx-ingress` namespace'leri oluşturabilirsiniz. Resmî dokümantasyon 10 kullanıcıya kadar küçük projelerde namespace'e gerek olmadığını söyler; ancak küçük projelerde bile loglama ve izleme gibi ek kaynaklar gerektiğinden kaynakları gruplamak her zaman iyi bir fikirdir.
2. **Ekipler arası çakışmaları önlemek.** İki ekip aynı cluster'ı kullanıyor ve ikisi de `my-app-deployment` adında ama farklı yapılandırmalı bir deployment oluşturuyorsa, ikinci ekip birinciyinkinin **üzerine yazar** — Jenkins gibi otomatik bir araç kullanıyorlarsa bunu fark etmezler bile. Her ekip kendi namespace'inde çalışırsa sorun ortadan kalkar. **Adlar yalnızca bir namespace içinde benzersiz olmak zorundadır**; başka bir ekip kendi namespace'inde kendi `webapp`'ını çalıştırabilir.
3. **Ortak kaynakları paylaşmak: staging ve development.** Aynı cluster'da hem staging hem development ortamı barındırıp NGINX Ingress controller veya Elastic Stack gibi ortak kaynakları bir kez kurarak iki ortamın da kullanmasını sağlayabilirsiniz.
4. **Blue/green deployment.** Aynı cluster'da iki farklı üretim sürümü (şu an aktif olan ve bir sonraki sürüm) farklı namespace'lerde çalışır; ikisi de ortak kaynakları kullanır.
5. **Erişimi ve kaynakları sınırlamak.** Her ekibe yalnızca kendi namespace'inde oluşturma/güncelleme/silme yetkisi verebilirsiniz (**RBAC** ile); böylece bir ekibin diğerinin işine yanlışlıkla müdahale etme riski azalır ve her ekip güvenli, izole bir ortama sahip olur. Ayrıca namespace başına **ResourceQuota** tanımlayarak bir namespace'in kullanabileceği CPU, RAM ve depolamayı sınırlayabilirsiniz; aksi takdirde bir ekip çok kaynak tüketir ve diğerlerinin uygulamaları zamanlanamaz ([Bölüm 9](09-kaynak-yonetimi.html)). Listeyle kaldırmak da kolaylaşır: bir namespace'teki nesneleri birlikte listeleyebilir veya silebilirsiniz.

![Namespace'lerle kaynak gruplama, ortak servislerin paylaşımı ve namespace'ler arası erişim](../assets/diagrams/namespace.svg "Özel diyagram")

## Namespace'lerin özellikleri

### Çoğu kaynağa başka bir namespace'ten erişilemez

Örneğin `project-a` namespace'indeki bir ConfigMap bir veritabanı service'ine referans veriyorsa, o ConfigMap'i `project-b` namespace'inde **kullanamazsınız**; aynı referansı içeren aynı ConfigMap'i `project-b`'de de oluşturmanız gerekir. **Secret'lar için de aynısı geçerlidir**: paylaşılan bir servisin kimlik bilgileri, ihtiyaç duyulan her namespace'te ayrı bir Secret olarak oluşturulmalıdır. Aynı şekilde pod'ların kullandığı ConfigMap, Secret ve PVC **pod ile aynı namespace'te** olmalıdır.

### Service'lere namespace'ler arasında erişilebilir

Paylaşılabilen kaynak **Service**'tir. ConfigMap'te service adının sonuna namespace eklenir:

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
  namespace: project-b
data:
  db_url: mysql-service.database    # <service-adı>.<namespace>
```

Bu sayede Elasticsearch veya NGINX gibi paylaşılan kaynakları başka namespace'lerden kullanabilirsiniz. Aynı namespace içindeyseniz kısa ad (ör. `mongodb`) yeter: cluster DNS onu aynı namespace'te bulur.

### Namespace bir güvenlik sınırı değildir

Namespace tek başına bir güvenlik duvarı **değildir**: ayrı kurallar (NetworkPolicy) engellemedikçe başka namespace'lerdeki pod'lar sizin Service'lerinize bağlanabilir ([Bölüm 16](16-network-policy.html)).

### Namespace'e ait olmayan kaynaklar

Bazı bileşenler bir namespace'te yaşamaz; cluster genelinde global olarak bulunur ve izole edilemez. Örnekler: **Node**, **PersistentVolume**, **StorageClass**, **Namespace**'in kendisi.

```bash
kubectl api-resources --namespaced=false   # namespace'e bağlı olmayan kaynaklar
kubectl api-resources --namespaced=true    # namespace'e bağlı kaynaklar
```

## Bir namespace içinde bileşen oluşturmak

Namespace belirtmezseniz bileşenler `default` namespace'inde oluşturulur. kubectl komutları da varsayılan olarak `default`'a bakar:

```bash
kubectl get configmap
kubectl get configmap -n default     # yukarıdakiyle aynı komut
```

Belirli bir namespace'e oluşturmanın iki yolu vardır:

```bash
# 1) Komut satırında bayrakla
kubectl apply -f mysql-configmap.yaml --namespace=my-namespace   # veya -n my-namespace
```

```yaml
# 2) Yapılandırma dosyasının metadata'sında (önerilen)
apiVersion: v1
kind: ConfigMap
metadata:
  name: mysql-configmap
  namespace: my-namespace
data:
  db_url: mysql-service.database
```

Bu durumda nesneyi görmek için de `kubectl get configmap -n my-namespace` yazmanız gerekir.

!!! tip "Neden metadata'da yazmalı?"
    1) Daha iyi belgelenir: yapılandırma dosyasına bakan herkes bileşenin **nerede** oluşturulacağını görür. 2) Yapılandırma dosyalarını otomatik olarak uygulayan pipeline'larda çok daha kullanışlıdır.

!!! warning "Sık yapılan hata"
    Pod'u `metadata.namespace: demo` ile oluşturup sonra `kubectl get pods` yazdığınızda `No resources found` görürsünüz. Hata yapmadınız; pod `demo` namespace'inde! Nesneleri yanlış namespace'te oluşturmak ya da yanlış namespace'te aramak çok kolay ve kafa karıştırıcı bir hatadır.

## Aktif namespace'i değiştirmek: kubens

Bir ekip tamamen kendi namespace'inde çalışıyorsa, her kubectl komutuna `-n` eklemek can sıkıcıdır. kubectl'in bunun için kutudan çıkan bir çözümü yoktur ama **kubens** adlı bir araç vardır (**kubectx** ile birlikte gelir):

```bash
brew install kubectx      # macOS; diğer sistemler için kubectx kurulum rehberine bakın
kubens                    # tüm namespace'leri listeler, aktif olanı vurgular
kubens my-namespace       # aktif namespace'i değiştirir
kubectl get pods          # artık -n vermeden my-namespace'e bakar
```

Aynı sonucu araç olmadan, kubeconfig context'inin namespace'ini değiştirerek de elde edebilirsiniz: `kubectl config set-context --current --namespace=my-namespace`. (Hatırlayın: nesnelerin varsayılan olarak gideceği yeri **context** belirler.)
