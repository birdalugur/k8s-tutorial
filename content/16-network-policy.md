# NetworkPolicy: Pod Trafiğini Kısıtlamak

[Bölüm 14](14-service.html)'te bir `busybox` pod'undan Service adıyla NGINX pod'larına ulaştık ve şunu fark ettik: **varsayılan olarak cluster'daki her pod, her pod'la konuşabilir**. Pod'ların iletişim kurması gerekir, evet; ama hangi pod'un hangi pod'la konuşabileceğine dair **kurallar** da koymamız gerekir. Bunun nesnesi **NetworkPolicy**'dir.

<!--TOC-->

## Varsayılan durum: herkes herkesle konuşur

Bir Deployment bir Service ile açıldığında cluster'daki diğer **tüm** pod'lar onun pod'larına erişebilir. Hatta **pod'lar namespace'ler arasında da konuşabilir**: farklı namespace'lerde olsalar bile, bir pod bir Service ile açılmışsa güvende değildir; diğer namespace'lerdeki pod'lar ona erişebilir. "Herkes herkesi seviyor" tablosu bir **güvenlik kabusudur**.

!!! info "NetworkPolicy'yi kim uygular?"
    NetworkPolicy nesnesini kurallara dönüştüren şey cluster'ın ağ eklentisidir (CNI). Calico, Cilium gibi NetworkPolicy destekleyen bir CNI kullanmalısınız; minikube'da örneğin `minikube start --cni=calico` ile başlatabilirsiniz. Desteklemeyen bir CNI'da politika oluşturulur ama hiçbir etkisi olmaz.

## Helikopter ebeveyn benzetmesi

NetworkPolicy'yi bir **helikopter ebeveyn** gibi düşünün: çocuğunun tepesinde sürekli dolaşan biri. "Sokaktaki Jimmy ile konuşmanı istemiyorum, iyi biri değil. Yalnızca yan komşunun oğlu Melvin ile konuş, o iyi bir çocuk." NetworkPolicy tam olarak böyle çalışır:

- **Ebeveyn** = NetworkPolicy,
- **Çocuk** = politikanın `podSelector` ile seçtiği pod'lar,
- **Kurallar** = kimden trafik alabilecekleri (**ingress**) ve kime trafik gönderebilecekleri (**egress**).

## NetworkPolicy manifesti, satır satır

Alta3'ün deyişiyle "göreceğiniz en kabus gibi manifest" — tüm NetworkPolicy'ler bu kadar büyük değildir; ama bunu anlarsanız hiçbir NetworkPolicy sizi korkutamaz:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: test-network-policy
  namespace: default             # (1) politika bir namespace'e atanır
spec:
  podSelector:                   # (3) hangi pod'lar kontrol ediliyor? ("çocuk")
    matchLabels:
      role: db
  policyTypes:                   # (2) neyi kontrol ediyor: Ingress, Egress veya ikisi
  - Ingress
  - Egress
  ingress:                       # (4) gelen trafik: şu kaynaklardan BİRİNDEN gelmeli
  - from:
    - ipBlock:
        cidr: 172.17.0.0/16      #     bu IP aralığından...
        except:
        - 172.17.1.0/24          #     ...bu alt aralık hariç
    - namespaceSelector:
        matchLabels:
          project: myproject     #     VEYA bu label'a sahip bir namespace'ten
    - podSelector:
        matchLabels:
          role: frontend         #     VEYA bu label'a sahip pod'lardan
    ports:
    - protocol: TCP
      port: 6379                 #     ve yalnızca bu porta
  egress:                        # (5) giden trafik: yalnızca şu hedeflere
  - to:
    - ipBlock:
        cidr: 10.0.0.0/24
    ports:
    - protocol: TCP
      port: 5978
```

1. **Namespace**: NetworkPolicy'ler, ResourceQuota ve LimitRange gibi **namespace'lere atanır** ve yalnızca o namespace'teki pod'ları etkiler. Kontrol etmek istediğiniz pod'ların namespace'ini hedeflemelisiniz.
2. **`policyTypes`**: Bu politikanın neyi kontrol edeceğinin listesi: gelen trafik (**Ingress**), giden trafik (**Egress**), ikisi veya biri.
3. **`podSelector`**: Deployment'lardaki gibi `matchLabels` ile hangi pod'ların kontrol edileceği. Burada: `default` namespace'inde `role: db` label'ına sahip pod'lar. (Label'lar Kubernetes'te çok önemlidir!)
4. **`ingress.from`**: Trafiğin şu kaynaklardan **birinden** gelmesi gerekir. Hepsini kullanmak zorunda değilsiniz, çoğu kişi kullanmaz:
    - **`ipBlock`**: Bir CIDR aralığı; `except` ile istisnalar tanımlanır.
    - **`namespaceSelector`**: Belirli bir label'a sahip **namespace**'ler (label namespace'in kendisindedir; label'ları her türlü nesneye koyabilirsiniz).
    - **`podSelector`**: Belirli label'a sahip pod'lar. Gerçekte en sık bu kullanılır.
    - **`ports`**: Seçilen pod'lar yalnızca bu port(lar)a trafik alabilir (6379; başka portlar da listelenebilir).
5. **`egress.to`**: Aynı dil, ters yön. `role: db` pod'ları yalnızca `10.0.0.0/24` aralığındaki hedeflere ve onların **5978** portuna trafik gönderebilir.

Özetle: *"default namespace'teki `role: db` label'lı tüm pod'lar: yalnızca bu IP aralığındaki pod'lardan **veya** o namespace'ten **veya** bu role sahip pod'lardan, yalnızca 6379 portuna gelen trafiği alabilirsiniz; yalnızca o IP aralığına, 5978 portuna trafik gönderebilirsiniz."*

!!! warning "Kurallar VEYA (OR) mantığıyla çalışır"
    `from` listesindeki öğeler **"veya"** durumlarıdır. Kuralları çok dikkatli ve kesin yazın ve bir test ortamında tam olarak istediğiniz şeyi yaptığını **test edin, test edin**. Ayrıca unutmayın: bir pod bir politika tarafından seçildiğinde, **politikanın izin vermediği hiçbir şeye izin verilmez**.

## Uygulamalı: önce default deny, sonra tek bir izin

### 1. Başlangıç: politika yok

```bash
kubectl get networkpolicy                            # No resources found
kubectl exec -it client -- wget -qO- demo-deploy     # index.html indirildi
```

### 2. Default deny

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: default
spec:
  podSelector: {}       # süslü parantezler = namespace'teki TÜM pod'lar
  policyTypes:
  - Ingress
  - Egress
```

`default` namespace'indeki tüm pod'lara nereden trafik alıp nereye gönderebilecekleri söylenmek üzere… Ama ne yapmamıza izin verildiğini söyleyen kurallar nerede? Hiç istisna vermedik. **Politikanın izin vermediği şeye izin yoktur**; bu yüzden buna **default deny** denir:

```bash
kubectl apply -f default-deny.yaml
kubectl exec -it client -- wget -qO- -T 5 demo-deploy   # askıda kalır, bağlanamaz
```

### 3. Yalnızca client'a izin ver

NGINX pod'larının yalnızca `client` pod'undan trafik kabul etmesini istiyoruz. Önce label'lara bakalım:

```bash
kubectl get pods --show-labels
# client                 run=client
# demo-deploy-...        app=demo-deploy,pod-template-hash=...
```

`podSelector`'ı tüm pod'lar yerine yalnızca Deployment pod'larını seçecek şekilde değiştirip, ingress'in yalnızca `run: client` label'lı pod'lardan gelebileceğini söyleyelim. Egress bizi şu an ilgilendirmiyor; NGINX pod'larına **giren** trafikle ilgileniyoruz:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny            # aynı politikayı güncelliyoruz
  namespace: default
spec:
  podSelector:
    matchLabels:
      app: demo-deploy          # artık yalnızca Deployment pod'ları
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          run: client           # yalnızca bu label'lı pod'lardan
```

```bash
kubectl apply -f default-deny.yaml
kubectl exec -it client -- wget -qO- demo-deploy    # yine çalışıyor!
```

Bu belirli etkileşime izin verecek şekilde politikayı yapılandırdık; Deployment pod'larının başka her etkileşimi yasaktır.

```mermaid
flowchart LR
    C["client pod<br/>run=client"] -- izin verildi --> D1["demo-deploy pod'ları<br/>app=demo-deploy"]
    X["diğer pod'lar"] -. engellendi .-> D1
    NP{{"NetworkPolicy<br/>podSelector: app=demo-deploy<br/>ingress.from: run=client"}} --- D1
```
