# Ingress: Alan Adı ve HTTPS ile Dış Erişim

Bir önceki bölümde uygulamayı NodePort veya LoadBalancer Service ile dışarı açtık. Ama gerçek bir ürün `http://192.168.0.12:31234` gibi bir adreste yaşamaz. Bu bölümde **Ingress** ile alan adı, path tabanlı yönlendirme ve **HTTPS** yapılandırmayı öğreneceğiz.

<!--TOC-->

## External Service yerine Ingress

Bir pod'unuz ve onun Service'i (`my-app-service`) olan basit bir cluster düşünün. Bir UI uygulamasının tarayıcıdan erişilebilir olması gerekir. Kolay yol bir **external service**'tir (NodePort/LoadBalancer): uygulamaya HTTP protokolüyle, **node'un IP adresi ve port** ile erişirsiniz. Bu, test için veya bir şeyi hızlıca denemek için iyidir; ama nihai ürün böyle görünmemelidir.

Nihai ürün şöyle olmalıdır:

- Uygulama için bir **alan adı** (`https://my-app.com`),
- **HTTPS** ile güvenli bağlantı.

Bunun yolu **Ingress** bileşenidir. External service yerine bir **internal service** (ClusterIP) kullanırsınız; uygulamayı IP ve port üzerinden açmazsınız. Tarayıcıdan gelen istek önce **Ingress**'e ulaşır, Ingress onu **internal service**'e yönlendirir, oradan da pod'a ulaşır.

```mermaid
flowchart LR
    B[Tarayıcı<br/>https://my-app.com] --> I[my-app Ingress]
    I --> S[my-app-service<br/>ClusterIP]
    S --> P1[my-app pod]
    S --> P2[my-app pod]
```

Birden çok web sitesi, site adına veya path'e göre bir Service seçen web trafiği yönlendirme kurallarıyla **tek bir giriş noktasını paylaşabilir**. Ingress, bu kurallar için bir Kubernetes nesnesidir.

## External Service ve Ingress manifestleri

Karşılaştırma için önce bir external service:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: myapp-external-service
spec:
  selector:
    app: myapp
  type: LoadBalancer        # dışarı açılır, harici bir IP atanır
  ports:
  - protocol: TCP
    port: 8080
    targetPort: 8080
    nodePort: 30510         # kullanıcının uygulamaya eriştiği port (30000-32767)
```

Ingress ile söz dizimi farklıdır:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: myapp-ingress
spec:
  rules:                         # yönlendirme kuralları
  - host: myapp.com              # kullanıcının tarayıcıya yazdığı adres
    http:                        # isteğin internal service'e İLETİLDİĞİ protokol
      paths:
      - path: /                  # alan adından sonraki URL path'i
        pathType: Prefix
        backend:                 # isteğin yönlendirileceği hedef
          service:
            name: myapp-internal-service   # internal service'in adı
            port:
              number: 8080                 # internal service'in portu
```

```yaml
apiVersion: v1
kind: Service
metadata:
  name: myapp-internal-service
spec:
  selector:
    app: myapp
  ports:                 # type yok → varsayılan ClusterIP; nodePort yok
  - protocol: TCP
    port: 8080
    targetPort: 8080
```

Dikkat edilecekler:

- **`rules`**: host'a gelen tüm isteklerin hangi internal service'e iletileceğini tanımlar.
- **`path`**: alan adından sonraki her şey (`/whatever`). Birden çok path kuralı tanımlanabilir (aşağıda).
- **`http`**: Bu, tarayıcının kullandığı protokolle (https) **karışmamalıdır**. Burada tanımlanan, isteğin **internal service'e iletildiği** protokoldür, yani ikinci adım.
- **`backend.service.name`**, internal service'in adıyla; **`port`**, internal service'in portuyla eşleşmelidir.
- External ve internal service arasındaki fark: internal service'te **üçüncü port (`nodePort`) yoktur** ve tür `LoadBalancer` değil, varsayılan `ClusterIP`'dir.
- **`host`**, geçerli bir alan adı olmalıdır ve bu alan adını, Kubernetes cluster'ınıza **giriş noktası** olan node'un IP adresine (veya cluster dışında giriş noktası olarak yapılandırdığınız sunucunun IP adresine) eşlemeniz gerekir.

## Ingress Controller

Ingress bileşenini tek başına oluşturmak, yönlendirme kurallarının çalışması için **yeterli değildir**. Ek olarak Ingress'in bir **uygulamasına (implementation)** ihtiyacınız vardır: **Ingress controller**.

![Ingress controller pod'u: tüm kuralları değerlendirir, yönlendirmeleri yönetir ve cluster'a giriş noktasıdır. İstek my-app ingress → my-app service → my-app pod yolunu izler.](../assets/frames/v4-ingress-controller.jpg "Kaynak: Video 4 — TechWorld with Nana, “Kubernetes Tutorial for Beginners”, 2:08:30")

Ingress controller, Kubernetes cluster'ınızın node'unda çalışan **başka bir pod (veya pod kümesi)** dir ve Ingress kurallarının değerlendirilmesini ve işlenmesini yapar:

- Cluster'da tanımladığınız **tüm kuralları değerlendirir** (50 kuralınız veya 50 Ingress bileşeniniz olabilir) ve belirli bir istek için hangi yönlendirme kuralının geçerli olduğuna karar verir.
- Tüm **yönlendirmeleri** yönetir.
- Yapılandırdığınız alan adı veya alt alan adlarına gelen tüm istekler için cluster'a **giriş noktasıdır (entrypoint)**.

Bu uygulamayı kurmak için birçok farklı **üçüncü taraf** uygulama arasından seçim yapmanız gerekir. Kubernetes'in kendisine ait olanı **Kubernetes NGINX Ingress Controller**'dır; başkaları da vardır. Ingress controller kurulduktan sonra Ingress kuralları oluşturabilirsiniz ve tüm yapılandırma çalışır.

!!! info "Ingress API ve Gateway API"
    Ingress API hâlâ çalışır ama artık **yeni özellik almaz** (dondurulmuştur). **Gateway API**, yeni özelliklerin eklendiği daha yeni yönlendirme nesneleri kümesidir; o da kurmanız gereken bir controller gerektirir.

### Cluster'ın önündeki giriş noktası

Cluster'ın dış istekleri alacak şekilde kurulumunu anlamak önemlidir. Bu, cluster'ınızın çalıştığı ortama bağlıdır:

```mermaid
flowchart LR
    subgraph Bulut["Bulut sağlayıcı (AWS, Google Cloud, Linode…)"]
      B1[Tarayıcı] --> LB[Cloud Load Balancer] --> IC1[Ingress Controller] --> S1[Service] --> P1[Pod]
    end
    subgraph BareMetal["Bare metal"]
      B2[Tarayıcı] --> PX["Harici proxy sunucu<br/>(tek public IP)"] --> IC2[Ingress Controller] --> S2[Service] --> P2[Pod]
    end
```

- **Bulut ortamı**: Sağlayıcının kendi uyguladığı bir **cloud load balancer** vardır. Tarayıcıdan gelen istekler önce bu LB'ye, oradan Ingress controller'a gider. Tek yol bu değildir ama en yaygın stratejilerden biridir. Avantajı: load balancer'ı kendiniz uygulamak zorunda kalmazsınız; minimum çabayla çalışır hâlde olur.
- **Bare metal ortam**: Bu kısmı kendiniz yapmanız gerekir: cluster'ın içinde ya da dışında ayrı bir sunucu olarak bir giriş noktası yapılandırırsınız. Türlerden biri, load balancer ve giriş noktası rolünü üstlenen yazılım veya donanım bir **harici proxy sunucusudur**. Bu ayrı sunucuya **public IP** verilir ve istekleri kabul etmek için portlar açılır; dışarıdan erişilebilen **tek** sunucu budur. Kubernetes cluster'ındaki sunucuların hiçbirinin public IP'si olmaz: **çok iyi bir güvenlik uygulaması**.

## Minikube'da uygulamalı: Dashboard için Ingress

```bash
minikube addons enable ingress        # Kubernetes NGINX Ingress Controller'ı otomatik başlatır
kubectl get pod -n kube-system        # (yeni sürümlerde: -n ingress-nginx) nginx ingress controller pod'u
```

Bu, production'da da güvenle kullanabileceğiniz üçüncü taraf uygulamalardan biridir; minikube onu kutudan çıktığı gibi sunar. Minikube cluster'ında **Kubernetes Dashboard** var ama şu an dışarıdan erişilemiyor. Onun internal service'i ve pod'u zaten olduğu için bir alan adıyla tarayıcıdan erişmek üzere bir Ingress kuralı oluşturacağız:

```bash
minikube dashboard --url    # (dashboard addon'u ilk kez etkinleştirir)
kubectl get all -n kubernetes-dashboard
```

```yaml
# dashboard-ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: dashboard-ingress
  namespace: kubernetes-dashboard     # service ve pod ile AYNI namespace
spec:
  rules:
  - host: dashboard.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: kubernetes-dashboard   # internal service (ClusterIP)
            port:
              number: 80                 # service'in dinlediği port
```

```bash
kubectl apply -f dashboard-ingress.yaml
kubectl get ingress -n kubernetes-dashboard --watch   # ADDRESS sütununun dolmasını bekleyin
# NAME                CLASS   HOSTS           ADDRESS          PORTS
# dashboard-ingress   nginx   dashboard.com   192.168.64.5     80
```

`dashboard.com` uydurma bir ad; hiçbir yerde kayıtlı değil ve hangi IP'ye çözüleceğini de yapılandırmadık. **Bunu her zaman yapılandırmanız gerekir.** Yerel olarak `/etc/hosts` dosyasının sonuna eşlemeyi ekleyin:

```bash
sudo sh -c 'echo "192.168.64.5 dashboard.com" >> /etc/hosts'
```

Artık tarayıcıda `dashboard.com` yazdığınızda istek minikube cluster'ına gelir, Ingress controller'a verilir, controller tanımladığımız kuralı değerlendirir ve isteği Service'e iletir: Kubernetes Dashboard açılır.

## Default backend

```bash
kubectl describe ingress dashboard-ingress -n kubernetes-dashboard
# Default backend:  default-http-backend:80 (<error: endpoints "default-http-backend" not found>)
```

Cluster'a gelen ve **hiçbir kurala eşlenmeyen** (hiçbir Service'e yönlendirme kuralı olmayan) bir istek bu **default backend** tarafından karşılanır. Bu Service tanımlı değilse Kubernetes isteği iletmeye çalışır, bulamaz ve varsayılan bir hata yanıtı alırsınız (ör. tanımlamadığınız bir path için "404 page not found").

İyi bir kullanımı: sayfa bulunamadığında **özel hata mesajları** tanımlamak. Böylece kullanıcılar anlamlı bir hata mesajı veya ana sayfaya yönlendirildikleri özel bir sayfa görür. Yapmanız gereken, **aynı adla (`default-http-backend`) ve port numarasıyla** bir internal service ve özel hata yanıtını gönderen bir pod/uygulama oluşturmaktır:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: default-http-backend
spec:
  selector:
    app: default-response-app
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8080
```

## Gelişmiş yönlendirme senaryoları

### Aynı host, birden çok path

Google'ın tek bir alan adı ama birçok servisi vardır: Analytics, Shopping, Calendar, Gmail… Hepsi aynı alan adıyla erişilebilen ayrı uygulamalardır. Benzer şekilde aynı ekosistemin parçası olan iki ayrı uygulamayı ayrı URL'lerde sunmak isterseniz:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: simple-fanout-example
spec:
  rules:
  - host: myapp.com
    http:
      paths:
      - path: /analytics          # myapp.com/analytics
        pathType: Prefix
        backend:
          service:
            name: analytics-service
            port:
              number: 3000
      - path: /shopping           # myapp.com/shopping
        pathType: Prefix
        backend:
          service:
            name: shopping-service
            port:
              number: 8080
```

### Alt alan adları (subdomain)

Bazı şirketler farklı uygulamaları URL path'leri yerine **alt alan adlarıyla** sunar: `myapp.com/analytics` yerine `analytics.myapp.com`. Bu durumda tek host ve çok path yerine **birden çok host** olur; her host bir alt alan adını temsil eder ve içinde isteği ilgili servise yönlendiren tek bir path bulunur:

```yaml
spec:
  rules:
  - host: analytics.myapp.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: analytics-service
            port:
              number: 3000
  - host: shopping.myapp.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: shopping-service
            port:
              number: 8080
```

## TLS (HTTPS) yapılandırma

Şimdiye kadar yalnızca HTTP istekleri için Ingress yapılandırması gördük. HTTPS iletimini yapılandırmak çok kolaydır: `rules` bölümünün üzerine bir **`tls`** özniteliği tanımlarsınız; içinde **aynı host** ve cluster'da oluşturmanız gereken, TLS sertifikasını tutan bir **Secret'a referans** (`secretName`) bulunur.

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: tls-example-ingress
spec:
  tls:
  - hosts:
    - myapp.com
    secretName: myapp-secret-tls
  rules:
  - host: myapp.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: myapp-internal-service
            port:
              number: 8080
```

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: myapp-secret-tls
  namespace: default          # Ingress ile AYNI namespace
type: kubernetes.io/tls       # TLS'e özel Secret türü
data:
  tls.crt: base64 ile kodlanmış sertifika içeriği
  tls.key: base64 ile kodlanmış anahtar içeriği
```

Üç küçük not:

1. `data` altındaki key'ler **tam olarak** `tls.crt` ve `tls.key` olarak adlandırılmalıdır.
2. Değerler, sertifika veya anahtarın dosya yolu ya da konumu **değil**, **dosya içeriğinin kendisidir**; tüm içeriği base64 ile kodlayıp buraya koyarsınız.
3. Secret, **Ingress bileşeniyle aynı namespace'te** oluşturulmalıdır; başka bir namespace'teki Secret'a referans veremezsiniz.

Bu birkaç satır, o host'a gelen HTTPS isteklerini internal service'e eşlemek için ihtiyacınız olan her şeydir.

![Ingress isteğinin yolculuğu: DNS → giriş noktası → Ingress controller → kural → Service → pod](../assets/diagrams/ingress-akisi.svg "Özel diyagram")
