# Service: Pod'lara Kararlı Erişim

Pod'lar sürekli doğar ve ölür; her yeni pod **yeni bir IP adresi** alır. Peki web uygulaması veritabanını nasıl bulur, kullanıcılar uygulamaya nasıl ulaşır? Bu bölüm Kubernetes networking'inin kalbini anlatıyor: **Service**.

<!--TOC-->

## Problem: IP adresleri hareketli bir hedeftir

Her pod kendi **dahili IP adresini** alır. Ama pod'lar **ephemeral**'dır: sık sık gelip giderler. Pod yeniden başladığında veya eskisi ölüp yerine yenisi geldiğinde **yeni bir IP adresi** alır. Deployment ölçeklendikçe, pod'lar silindikçe IP adresleri sürekli değişir. Pod IP'lerini doğrudan kullanmak mantıksızdır: her pod yeniden oluşturulduğunda ayarları güncellemek zorunda kalırdınız.

Pod IP'leri nereden gelir? Cluster'daki **her worker node'a dahili bir IP aralığı** atanır (ör. node1 → `10.2.1.x`, node2 → `10.2.2.x`); pod, başladığı node'un aralığından bir IP alır.

```bash
kubectl get pod -o wide     # IP ve NODE sütunlarıyla
# NAME                 READY  STATUS   IP          NODE
# webapp-...-kqfql     1/1    Running  10.244.0.5  node1
# webapp-...-9wbjs     1/1    Running  10.244.0.6  node1
```

## Service nedir?

**Service**, pod gibi bir Kubernetes bileşenidir ama bir **process değildir**; bir IP adresini temsil eden bir **soyutlama katmanıdır**. Bir grup pod'un önünde durur ve şunları sağlar:

1. **Kararlı (stable/static) bir IP adresi**: pod ölse bile değişmez. Service'in ve pod'un yaşam döngüleri birbirine bağlı değildir.
2. **Kararlı bir DNS adı**: cluster'ın kendi DNS'i, Service'in adını onun IP'sine çözer. Uygulamalar birbirlerini **adla** bulur.
3. **Load balancing**: Bir mikroservisin veya MySQL'in 3 replikası olduğunda Service her isteği alır ve pod'lardan birine iletir. İstemciler her pod'u tek tek çağırmak yerine tek bir sabit adresi çağırır.
4. **Gevşek bağlılık (loose coupling)**: hem cluster içi iletişim için hem de dış dünyadan (tarayıcı istekleri) gelen trafik için.

![Web uygulaması veritabanını IP ile değil mongodb adıyla arar; cluster DNS bu adı Service'in cluster IP'sine çevirir ve Service isteği o anda veritabanını çalıştıran pod'a iletir.](../assets/frames/v2-service-cluster-dns.jpg "Kaynak: Video 2 — Anton Putra, “Kubernetes Explained for Beginners”, 08:35")

```yaml
apiVersion: v1
kind: Service
metadata:
  name: mongodb          # cluster DNS'teki ad: diğer pod'lar "mongodb" diye bağlanır
spec:
  selector:
    app: mongodb         # bu label'a sahip pod'lara trafik gönder
  ports:
  - protocol: TCP
    port: 27017          # Service'in portu
    targetPort: 27017    # pod/container'ın portu
```

## Service hangi pod'lara ve hangi porta iletir?

### selector ve endpoints

Service, üye pod'larını (**endpoint pod'larını**) `selector` ile belirler: pod'ların taşıması gereken label'ların key-value listesi. Service, **selector'daki label'ların hepsine** (yalnızca birine değil) sahip olan pod'ları eşleştirir. Örneğin bir Deployment `app: my-app` ve `type: microservice` label'lı 3 replika oluşturuyorsa ve Service selector'ı bu iki label'ı içeriyorsa, üç pod'un hepsi endpoint olarak kaydedilir. Label'lar ve selector'ların ayrıntısı [Bölüm 6](06-labels-selectors.html)'da.

Kubernetes bir Service oluşturduğunda, **aynı adla bir Endpoints nesnesi** de oluşturur ve hangi pod'ların Service'in üyesi olduğunu bununla takip eder. Bu dinamiktir: yeni bir pod replikası oluştuğunda veya bir pod öldüğünde endpoint listesi güncellenir.

![Service webapp, cluster IP'si 10.99.216.68 olan kararlı bir adres sunar; endpoint listesinde yalnızca Ready olan iki pod'un IP'si (10.244.0.5, 10.244.0.6) bulunur.](../assets/frames/v2-service-endpoints.jpg "Kaynak: Video 2 — Anton Putra, “Kubernetes Explained for Beginners”, 22:35")

```bash
kubectl describe service mongodb    # Selector, TargetPort ve Endpoints alanları
kubectl get endpoints mongodb
kubectl get pod -o wide             # endpoint IP'lerinin doğru pod'lara ait olduğunu doğrulayın
```

!!! info "Yalnızca Ready pod'lar endpoint olur"
    Readiness probe'u başarısız olan bir pod endpoint listesinden çıkarılır ve trafik almaz ([Bölüm 10](10-probes.html)).

### port ve targetPort

- **`targetPort`**: İsteğin iletileceği **pod üzerindeki port**. Keyfi değildir: container içindeki uygulamanın **dinlediği porta** eşleşmelidir (NGINX için 80; bu "taşa yazılmıştır").
- **`port`**: **Service'in kendi portu**. Keyfidir; istediğiniz değeri verebilirsiniz. Service'in IP'sine bu porttan gelen istekler `targetPort`'a eşlenir.

Bir pod'da birden çok container olduğunda hangi container'a ulaşacağınızı bu eşleme belirler:

![port/targetPort eşlemesi: demo-svc'nin 3423 portu pod'daki Nginx container'ının 80 portuna, 4444 portu ise aynı pod'daki Webby container'ının 8888 portuna gider.](../assets/frames/v3-port-targetport.jpg "Kaynak: Video 3 — Alta3 Research, “Kubernetes Zero to Hero”, 2:32:30")

```yaml
apiVersion: v1
kind: Service
metadata:
  name: demo-svc
spec:
  selector:
    dem: pods
  ports:
  - name: nginx
    protocol: TCP
    port: 3423
    targetPort: 80
  - name: webby
    protocol: TCP
    port: 4444
    targetPort: 8888
```

### Multi-port Service

Bir MongoDB pod'unda veritabanı container'ının (27017) yanında Prometheus için metrik toplayan bir **mongodb-exporter** container'ı (9216) çalıştığını düşünün. Service iki farklı isteği karşılamalıdır: veritabanına konuşmak isteyen istemciler ve exporter'a konuşmak isteyen Prometheus. Service'te **iki port** açılır.

![Multi-port Service: tek bir ClusterIP Service, 27017 portunu mongo-db uygulamasına, 9216 portunu Prometheus'un kazıdığı mongo-db exporter'ına yönlendirir.](../assets/frames/v4-multi-port-service.jpg "Kaynak: Video 4 — TechWorld with Nana, “Kubernetes Tutorial for Beginners”, 3:26:30")

```yaml
  ports:
  - name: mongodb
    protocol: TCP
    port: 27017
    targetPort: 27017
  - name: mongodb-exporter
    protocol: TCP
    port: 9216
    targetPort: 9216
```

!!! warning "Birden çok port varsa adlandırın"
    Tek port varsa `name` isteğe bağlıdır ("anonim" bırakabilirsiniz). **Birden çok port tanımlıyorsanız her birine ad vermeniz zorunludur.**

## kube-proxy: Service'ler perde arkasında nasıl çalışır?

Service bir process değilse trafiği kim yönlendirir? **kube-proxy**. kubelet gibi o da **cluster'daki her node'da** çalışır ve Service'lerin hangi pod IP'lerine işaret ettiğini bildiği yönlendirme tablolarına (iptables) erişir.

![Her node'daki kube-proxy aynı Service tablosuna sahiptir: "Zombie" Service'i üç pod IP'sine (10.1.3.1, 10.1.3.2, 10.1.2.1) işaret eder. node-3'teki bir pod, node-2'deki bir pod'a yönlendirilebilir.](../assets/frames/v3-kube-proxy-tablolari.jpg "Kaynak: Video 3 — Alta3 Research, “Kubernetes Zero to Hero”, 2:39:30")

- Bir pod "zombie" Service'ine ulaşmak istediğinde kube-proxy tablosuna bakar ve Service'in işaret ettiği **üç IP**'den birini seçer.
- Seçim varsayılan olarak **round robin** (veya rastgele) yapılır: son seferinde `10.1.3.1`'e gönderdiyse bu sefer `10.1.3.2`'ye gönderir. Bu nedenle Service'in **rastgele bir pod seçen bir load balancer** olduğunu söyleriz.
- kube-proxy seçim yapmadan önce pod'un **sağlıklı** olduğundan emin olur: pod hâlâ `ContainerCreating`'de veya hata veriyorsa atlanır ve sıradakine geçilir.
- **Tüm node'lardaki tablolar aynıdır.** 1 node da olsa 50 node da olsa, hangi kube-proxy'ye giderseniz gidin aynı yönlendirme bilgisine erişirsiniz.
- Pod'un hangi node'da olduğu **önemli değildir**: node-3'teki bir pod node-2'deki bir pod'la konuşabilir. Pod'lar zaten kaotik biçimde oluşturulup yok edildiği için "bu pod benimle aynı node'da mı?" diye düşünmeye vakit yoktur.

## Uygulamalı: kubectl expose ve pod'dan pod'a iletişim

Service'i manifest yerine tek bir komutla da oluşturabilirsiniz:

```bash
kubectl expose deployment demo-deploy --port=80   # ClusterIP Service oluşturur (adı: demo-deploy)
kubectl get svc
kubectl get pods -o wide
watch kubectl describe service demo-deploy        # Endpoints: 3 pod IP'si
```

Şimdi Deployment'ı ölçekleyip Service'i izleyin:

```bash
kubectl scale deployment demo-deploy --replicas=1    # Service otomatik olarak tek IP'yi izler
kubectl scale deployment demo-deploy --replicas=10   # 10 endpoint IP'si
```

Pod'lar ne kadar kaotik oluşup yok olsa da tüm değişen IP adreslerinin arasında **Service'in IP'si ve adı sabit kalır**: uygulamanızın konuşacağı nokta budur.

Diğer pod'lardan erişimi deneyelim. `busybox` image'ı `wget`/`curl` gibi komutları çalıştırmanıza izin verir:

```bash
kubectl run client --image=busybox -- sleep 3600
kubectl exec -it client -- wget -qO- demo-deploy    # Service adıyla!
# <title>Welcome to nginx!</title> ...
```

Pod'dan pod'a iletişim kurduk: `client`, Service adı (`demo-deploy`) üzerinden NGINX pod'larından `index.html`'i indirdi. Şu an cluster'daki **her pod** bunu yapabilir. Bu "barış ve sevgi" tablosu bir güvenlik kabusudur; buna [Bölüm 16](16-network-policy.html)'da NetworkPolicy ile çözüm getireceğiz.

## Service türleri

`spec.type` dört farklı davranış seçer. Her tür **bir öncekinin üzerine inşa edilir**: LoadBalancer ⊃ NodePort ⊃ ClusterIP.

![Service türleri: ClusterIP, Headless, NodePort ve LoadBalancer](../assets/diagrams/service-tipleri.svg "Özel diyagram")

### ClusterIP (varsayılan)

En yaygın türdür ve `type` belirtmezseniz otomatik olarak seçilir. **Yalnızca cluster içinden** erişilebilir; dış trafik doğrudan bir ClusterIP Service'e ulaşamaz. Buna "**internal service**" da denir.

Tipik akış: Tarayıcıdan gelen istek **Ingress** tarafından karşılanır; Ingress kuralları isteği Service **adıyla** bir Service'e iletir; DNS çözümlemesi bu adı Service'in IP'sine eşler; Service isteği endpoint pod'lardan birine `targetPort` üzerinden gönderir. Mikroservis de veritabanıyla yine bir ClusterIP Service üzerinden konuşur (ör. `mongodb-service` → MongoDB pod'larından biri).

### Headless Service

Her istek Service'in endpoint'lerinden **rastgele** birine gider. Peki bir istemci **belirli bir pod'la** doğrudan konuşmak isterse veya endpoint pod'ların Service üzerinden geçmeden **birbirleriyle** doğrudan iletişim kurması gerekirse?

Bunun en yaygın kullanım senaryosu **stateful uygulamalardır** ([Bölüm 13](13-statefulset.html)): MySQL'de yalnızca master yazar, worker'lar senkronize olmak için master'a bağlanmalıdır; yeni bir worker, veriyi klonlamak için doğrudan **en son worker'a** bağlanır.

Bir istemcinin pod IP'lerini öğrenmesi için iki yol vardır:

1. Kubernetes API server'ını çağırıp pod listesini almak. Ama bu uygulamanızı Kubernetes API'sine fazla bağlar ve her bağlantı için tüm listeyi çekmek verimsizdir.
2. **DNS lookup** ile. Normalde bir Service için DNS sorgusu **tek bir IP** döner: Service'in cluster IP'si. Ama Service oluştururken **`clusterIP: None`** ayarlarsanız, DNS sunucusu **pod IP'lerini** döner. İstemci basit bir DNS sorgusuyla Service'in üyesi olan pod'ların IP'lerini alır ve istediği pod'a (veya hepsine) bağlanır.

![Headless Service: clusterIP: None ayarlandığında Kubernetes Service'e bir cluster IP atamaz ve DNS doğrudan pod IP'lerini döner.](../assets/frames/v4-headless-service.jpg "Kaynak: Video 4 — TechWorld with Nana, “Kubernetes Tutorial for Beginners”, 3:30:00")

```yaml
apiVersion: v1
kind: Service
metadata:
  name: mongodb-service-headless
spec:
  clusterIP: None          # headless!
  selector:
    app: mongodb
  ports:
  - protocol: TCP
    port: 27017
    targetPort: 27017
```

`kubectl get svc` çıktısında headless Service'in `CLUSTER-IP` sütununda `None` görünür. Stateful uygulamalarda genellikle **iki Service yan yana** bulunur: olağan load balancing için normal bir ClusterIP Service ve master'a doğrudan yazma veya pod'ların veri senkronizasyonu için bir headless Service.

### NodePort

`type: NodePort`, **her worker node'da sabit bir port** üzerinden erişilebilen bir Service oluşturur. ClusterIP'nin aksine dış trafiğe açıktır: tarayıcı isteği Ingress yerine doğrudan **worker node'un IP'si ve nodePort**'una gelir. Cluster dışından **kubectl kullanmadan** erişim sağlayan en ilkel Service türüdür.

![NodePort Service: nodePort 30008 node'da, port 3200 Service'in ClusterIP'sinde, targetPort 3000 pod'da açıktır. nodePort değeri 30000-32767 aralığında olmalıdır.](../assets/frames/v4-nodeport-yaml.jpg "Kaynak: Video 4 — TechWorld with Nana, “Kubernetes Tutorial for Beginners”, 3:32:30")

```yaml
apiVersion: v1
kind: Service
metadata:
  name: ms-service-nodeport
spec:
  type: NodePort
  selector:
    app: microservice-one
  ports:
  - protocol: TCP
    port: 3200          # Service (ClusterIP) portu
    targetPort: 3000    # pod portu
    nodePort: 30008     # her node'da açılan port: 30000-32767
```

- `nodePort` değeri **30000-32767** aralığında olmalıdır; dışındaki değerler kabul edilmez. Belirtmezseniz otomatik atanır. NodePort'lar bu yüzden çok tanınabilirdir.
- NodePort Service oluşturduğunuzda, yönlendireceği bir **ClusterIP Service otomatik oluşturulur**; `kubectl get svc` NodePort'un cluster IP'sini ve açık portlarını gösterir (`3200:30008/TCP`).
- Service **tüm worker node'lara yayılır**: pod hangi node'da olursa olsun, istek herhangi bir node'a gelebilir.

![NodePort: istemci herhangi bir node'un IP'sine ve nodePort 31234'e gider; o node'daki kube-proxy round robin ile pod'lardan birini seçer, pod başka bir node'da olabilir.](../assets/frames/v3-nodeport.jpg "Kaynak: Video 3 — Alta3 Research, “Kubernetes Zero to Hero”, 2:43:30")

`curl 192.168.0.12:31234` ile node-3'e istek gönderdiğinizi düşünün. kube-proxy "zombie'ye erişmeye çalışıyorsun" der ve round robin ile pod seçer; seçilen `10.1.3.2` ise isteği node-3'e gönderdiğiniz hâlde node-2'deki bir pod'a ulaşırsınız. Bu tamamen normaldir: 50 node'luk bir cluster'da tek bir pod olsaydı doğru node'u tahmin etme şansınız 1/50 olurdu.

**Demo:**

```bash
kubectl port-forward pod/nginx-configured 2224:80 &   # önce port-forward ile (kubectl erişimi gerekir)
curl localhost:2224/static/nginx.txt                  # "You done did a networking"

kubectl expose pod nginx-configured --type=NodePort --port=80   # varsayılan ClusterIP olurdu
kubectl describe svc nginx-configured     # Type: NodePort, NodePort: 30337 (otomatik atandı)
kubectl get nodes -o wide                 # node IP'leri
curl 10.14.24.245:30337/static/nginx.txt  # 1. node — kubectl yok, özel izin yok!
curl <2.-node-IP>:30337/static/nginx.txt  # 2. node — yine çalışır: kube-proxy her yerde
```

!!! warning "NodePort production için uygun değildir"
    NodePort ile her worker node'da dış istemcilerin doğrudan konuşabileceği portlar açarsınız; istemciler worker node'lara doğrudan erişir. Tüm Service'ler NodePort olsaydı node'larda bir sürü açık port olurdu: **ne verimli ne güvenli**. NodePort'u bir Service'i hızlıca test etmek için kullanın. (CKA/CKAD sınavında NodePort sorusu çıkması neredeyse garantidir.)

### LoadBalancer

`type: LoadBalancer` ile Service, **bulut sağlayıcısının yerel (native) load balancer**'ı üzerinden dışarıdan erişilebilir hâle gelir. Google Cloud, AWS, Azure, Linode, OpenStack… hepsi bunu sunar.

![LoadBalancer: istemci node'lara değil, cluster dışındaki load balancer'ın (203.0.113.42) dış IP'sine gider; LB de node port'ları kullanarak seçtiği pod'a yönlendirir.](../assets/frames/v3-loadbalancer.jpg "Kaynak: Video 3 — Alta3 Research, “Kubernetes Zero to Hero”, 2:44:30")

- LoadBalancer Service oluşturduğunuzda Kubernetes **NodePort ve ClusterIP Service'lerini otomatik oluşturur**; bulut platformunun harici load balancer'ı trafiği bunlara yönlendirir.
- `nodePort` worker node'da açılır ama **dışarıdan doğrudan erişilemez**; yalnızca load balancer üzerinden erişilir. Giriş noktası önce load balancer olur, o da trafiği worker node'daki node port'a ve dahili cluster IP'ye yönlendirir.
- Load balancer, kube-proxy'nin round robin'inden ("gerçek load balancing değil") farklı olarak hangi pod'un seçileceğine **bilinçli bir karar** verebilir.
- **Kubernetes load balancer ile gelmez.** Sağladığınız bir LB ile çalışmaya hazırdır ama bunu sizin sağlamanız gerekir: cluster dışında, dışa dönük IP'si olan bir makine. Bulutta sağlayıcı sizin için bir LB oluşturur (ve **her LB için ücret alır**).

![Web uygulamasının Service'i LoadBalancer olarak değiştirildi: bulut sağlayıcısı 203.0.113.10 dış IP'li bir load balancer kurar ve meslektaşın tarayıcısı Team directory'yi açar. mongodb ClusterIP olarak içeride kalır.](../assets/frames/v2-loadbalancer-service.jpg "Kaynak: Video 2 — Anton Putra, “Kubernetes Explained for Beginners”, 13:35")

```yaml
apiVersion: v1
kind: Service
metadata:
  name: webapp
spec:
  type: LoadBalancer
  selector:
    app: webapp
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8080
```

```bash
kubectl get svc webapp
# NAME     TYPE           CLUSTER-IP     EXTERNAL-IP    PORT(S)
# webapp   LoadBalancer   10.99.216.68   203.0.113.10   80:31512/TCP
```

!!! tip "Minikube'da EXTERNAL-IP <pending>"
    Minikube gibi bir load balancer sağlayıcısı olmayan yerel cluster'larda `EXTERNAL-IP` sütunu sonsuza kadar `<pending>` kalır. Erişim için `minikube service <service-adı>` komutunu kullanın; minikube Service'e bir URL atayıp tarayıcıda açar ([Bölüm 18](18-uygulamali-proje.html)).

### Hangi tür ne zaman?

| Tür | Erişim | Kullanım |
|---|---|---|
| **ClusterIP** | Yalnızca cluster içi | Veritabanları, dahili servisler, Ingress arkasındaki uygulamalar |
| **Headless** (`clusterIP: None`) | DNS ile doğrudan pod IP'leri | StatefulSet'ler, pod'ların birbirleriyle doğrudan konuşması |
| **NodePort** | `<node-IP>:30000-32767` | Hızlı test, sınav; production için değil |
| **LoadBalancer** | Bulut LB'nin dış IP'si | Dışarı açılan uygulamalar (her LB ücretlidir) |

Gerçek bir kurulumda dış bağlantı için NodePort kullanmazsınız. Tarayıcıdan erişilen bir uygulama için ya **Ingress** yapılandırırsınız (Ingress'in yönlendirdiği dahili ClusterIP Service'lerle) ya da bulut platformunun yerel load balancer'ını kullanırsınız. Sıradaki bölümün konusu: **Ingress**.
