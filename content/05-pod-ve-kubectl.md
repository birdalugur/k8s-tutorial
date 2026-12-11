# Pod ve Temel kubectl Komutları

Pod, Kubernetes'in çalıştırdığı **en küçük birimdir**. Bu bölümde pod'un ne olduğunu, yaşam döngüsünü ve pod'larla çalışırken her gün kullanacağınız kubectl komutlarını (oluşturma, inceleme, hata ayıklama, silme) uygulamalı olarak öğreneceğiz.

<!--TOC-->

## Pod nedir?

- Pod, **bir container'ın üzerindeki soyutlama katmanıdır**: container için bir çalışma ortamı oluşturur. Kubernetes container'ları değil pod'ları yönetir; böylece container teknolojisi soyutlanır ve siz yalnızca Kubernetes katmanıyla etkileşirsiniz.
- Bir pod, **aynı ağ adresini paylaşan bir veya daha fazla container** içerir.
- **Genellikle bir pod'da tek bir uygulama container'ı** çalışır. Birden çok container yalnızca bir ana uygulama container'ı ve ona eşlik eden bir **yardımcı (helper / sidecar)** container olduğunda tercih edilir (ör. ana servisin loglarını toplayıp bir yere gönderen bir sidecar).
- Örneğimizde uygulamanın her kopyası kendi pod'unda çalışır; MongoDB de öyle.

### Pod'un ağ kimliği

Kubernetes kutudan çıktığı gibi bir sanal ağ sunar: **her pod kendi IP adresini alır** (container değil, pod). Bu dahili bir adrestir; pod'lar birbirleriyle bu IP'ler üzerinden konuşabilir. IP adresinin yanında her pod'un bir **adı** da vardır.

### Pod'lar geçicidir (ephemeral)

- Bir pod, scheduler'ın seçtiği node'dan **asla taşınmaz**.
- **Container çökerse**, kubelet onu **aynı pod içinde** yeniden başlatır; pod adını ve adresini korur (pod'un `RESTARTS` sayacı artar).
- Ama **pod'un kendisi silinirse** veya **node'u bozulursa** (ör. uygulama çöktü, node'un kaynakları bitti), o pod sonsuza dek gider. Yerini yalnızca **yeni bir pod** alabilir ve yeni pod büyük olasılıkla **yeni bir IP adresi** alır.

Peki yerine geçecek pod'u kim oluşturur? Pod'u doğrudan siz oluşturduysanız: **hiç kimse**. Böyle "çıplak" (bare) bir pod'u izleyen bir controller yoktur; silerseniz silinmiş olarak kalır. İşte bu yüzden üretimde pod'lar nadiren tek başına oluşturulur; **Deployment** gibi nesnelerle yönetilir ([Bölüm 7](07-deployment-replicaset.html)). IP değişikliği sorununu ise **Service** çözer ([Bölüm 14](14-service.html)).

```mermaid
stateDiagram-v2
    [*] --> Pending: kubectl apply (API server kabul etti)
    Pending --> ContainerCreating: scheduler node atadı,<br/>kubelet image çekiyor
    ContainerCreating --> Running: container başladı
    Running --> Running: container çöktü →<br/>kubelet aynı pod'da yeniden başlatır (RESTARTS++)
    Running --> CrashLoopBackOff: sürekli çöküyor
    CrashLoopBackOff --> Running: düzeldi
    Running --> Terminating: pod silindi / node bozuldu
    Terminating --> [*]: pod sonsuza dek gider<br/>(yerine yalnızca YENİ pod gelebilir)
```

## İlk pod: oluşturmak, listelemek, incelemek, silmek

### Manifest

Kubernetes dokümantasyonundaki basit pod manifestini `pod-manifest.yaml` olarak kaydedin:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: nginx
spec:
  containers:
  - name: nginx
    image: nginx:1.14.2
    ports:
    - containerPort: 80
```

Birden fazla container isteseydiniz `containers` listesine yeni bir tireli öğe eklerdiniz:

```yaml
spec:
  containers:
  - name: nginx
    image: nginx:1.14.2
  - name: nginx2
    image: xyz        # başka bir image
```

### kubectl get

En temel komuttur; istediğiniz nesne türünün listesini döndürür.

```bash
kubectl get pods
# No resources found in default namespace.
```

Bu, cluster'da hiç pod olmadığı anlamına gelmez; yalnızca **mevcut namespace'te** (`default`) pod olmadığı anlamına gelir (namespace'ler [Bölüm 8](08-namespace.html)'de).

### kubectl apply

```bash
kubectl apply -f pod-manifest.yaml
# pod/nginx created
kubectl get pods
# NAME    READY   STATUS              RESTARTS   AGE
# nginx   0/1     ContainerCreating   0          3s
kubectl get pods
# NAME    READY   STATUS    RESTARTS   AGE
# nginx   1/1     Running   0          12s
```

Çıktıyı okumak:

- **READY `0/1`**: Pod'da 1 container var, 0 tanesi hazır (hâlâ oluşturuluyor). `1/1` olunca tüm container'lar hazırdır.
- **STATUS**: `ContainerCreating`, `Running`, `Pending`, `CrashLoopBackOff`…
- **RESTARTS**: Çok sayıda restart görmek **büyük bir kırmızı bayraktır**: bir şey pod'un ölmesine neden oluyor ve muhtemelen düzeltilmesi gerekiyor.

Faydalı varyasyonlar:

```bash
kubectl get pods -o wide        # IP adresi ve node gibi ek sütunlar
kubectl get pods -w             # watch: değişiklikler oldukça çıktıyı güncelle
kubectl get pods -A             # tüm namespace'ler (--all-namespaces)
kubectl get all                 # cluster'daki (namespace'teki) tüm bileşenler
kubectl get all | grep mongodb  # adına göre filtrele
```

### kubectl describe

`get` basit bir liste döndürürken `describe` **çok daha fazla bilgi** verir. Kaynakların beklediğiniz gibi oluşturulup oluşturulmadığını kontrol etmek için harikadır.

```bash
kubectl describe pod nginx
```

Çıktının en altında **Events** bölümü vardır: image çekildi (`Pulled`), container oluşturuldu (`Created`), başlatıldı (`Started`)… Bir kaynak bozuksa, çalışmıyorsa **ilk başvuracağınız araç `describe` olmalıdır**; neyi yanlış yaptığınızı genellikle buradan görürsünüz.

### kubectl delete

Her güzel şeyin bir sonu var. En kolay iki yol:

```bash
# 1) "Seni ben yarattım, seni ben yok ederim": oluşturduğunuz dosyayla
kubectl delete -f pod-manifest.yaml

# 2) Manifest elinizde değilse: tür + ad
kubectl delete pod nginx
```

Böylece bir pod'u oluşturdunuz, incelediniz ve sildiniz.

## Hızlı pod: kubectl run

`kubectl run`, manifest kullanmadan pod oluşturmanın "hızlı ve kirli" yoludur:

```bash
kubectl run demo-pod --image=nginx
```

## Pod'a erişmek ve içine girmek

### kubectl port-forward

Yerel makinenizdeki bir portu pod'daki container portuna bağlar:

```bash
kubectl port-forward demo-pod 2224:80
# Forwarding from 127.0.0.1:2224 -> 80
```

- Sağdaki **container portu** değiştirilemez: NGINX container'ları HTTP'yi 80 portunda sunar.
- Soldaki **yerel port**, sisteminizde boş olan herhangi bir TCP portu olabilir (burada 2224).

Komut terminali meşgul eder; başka bir terminalde (veya tmux ile bölünmüş ekranda):

```bash
curl localhost:2224
# <h1>Welcome to nginx!</h1> ...
```

Cluster'ınızdaki bir container'ın içinde çalışan NGINX'in karşılama sayfasını görüyorsunuz. `Ctrl+C` ile port-forward durur; tekrar `curl` yaparsanız `Failed to connect` alırsınız.

!!! note "port-forward bir geliştirme aracıdır"
    `kubectl port-forward` bir Service adına da yönlendirilebilir (`kubectl port-forward svc/webapp 8080:80`). Ama kubectl o adı **yalnızca bir kez**, pod'lardan birini seçmek için kullanır; ardından her isteği API server üzerinden **o tek pod'a** taşır. O pod silinirse forward sessizce çalışmaya devam ediyormuş gibi görünür ama sonraki isteğiniz başarısız olur ve `lost connection to pod` hatası alırsınız. [Uygulamalı Proje](18-uygulamali-proje.html) bölümü bunu canlı gösterir.

### kubectl exec

Çalışan bir container'da komut çalıştırır; `-it` (interactive terminal) ile bir kabuk açabilirsiniz:

```bash
kubectl exec -it demo-pod -- sh          # veya -- /bin/bash
```

Komut satırınız değişir; artık NGINX container'ının içindesiniz ve (örneğin root kullanıcı olarak) yapılandırma değişiklikleri yapabilirsiniz:

```bash
mkdir -p /var/www
echo "Help! I'm stuck in a container and I can't get out" > /var/www/index.html
exit
```

!!! warning "Container'daki araçlarla sınırlısınız"
    `exec` ile açtığınız kabukta yalnızca o anda **container'da kurulu olan araçları** kullanabilirsiniz. NGINX image'ında `vim` yoktur; o yüzden yukarıda `echo` ile dosya yazdık.

### kubectl cp

Yerel dosyaları pod'a, pod'daki dosyaları yerele kopyalar:

```bash
kubectl cp nginx.conf demo-pod:/etc/nginx/nginx.conf   # mevcut dosyanın üzerine yazar
kubectl exec -it demo-pod -- nginx -s reload           # değişikliklerin devreye girmesi için
```

Kendi `index.html`'imiz ve onu gösteren özel bir `nginx.conf` ile `curl localhost:2224` artık özel sayfamızı döndürür.

### "Boşuna bir egzersiz": container'lar durumsuzdur

Şimdi pod'u (yanlışlıkla!) silip aynı komutla yeniden oluşturalım:

```bash
kubectl delete pod demo-pod
kubectl run demo-pod --image=nginx
kubectl port-forward demo-pod 2224:80
curl localhost:2224      # varsayılan NGINX sayfası — tüm emeğimiz gitti!
```

Hiçbir değişiklik kalıcı olmadı. Çünkü **container'lar stateless'tır**: tüm değişiklikler eski container'a yapılmıştı; eski container öldü ve değişiklikler onunla birlikte gitti. `exec` ve `cp` test için harikadır ama üretimde yapılandırmayı böyle yönetmezsiniz. Sürekli ölen pod'lara yapılandırmayı nasıl iteceğimizin cevabı **ConfigMap**'tir ([Bölüm 11](11-configmap-secret.html)); kalıcı veri için ise **volume**'ler ([Bölüm 12](12-volume-kalici-depolama.html)).

## Loglar: kubectl logs

Pod içindeki **her container kendi loglarını üretir**; loglar, container'ın **standard output (stdout)** ve **standard error (stderr)** çıktısıdır. Uygulamanın gerçekte ne yazdırdığını görmek hata ayıklamada çok yardımcı olur.

İki container'lı bir pod ile deneyelim. Her ikisi de `busybox` çalıştırıp sonsuz döngüde tarih ve sayaç yazdırıyor; biri her saniye, diğeri her 3 saniyede:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: counter
spec:
  containers:
  - name: count
    image: busybox
    args: [/bin/sh, -c, 'i=0; while true; do echo "$i: $(date)"; i=$((i+1)); sleep 1; done']
  - name: count-by-three
    image: busybox
    args: [/bin/sh, -c, 'i=0; while true; do echo "$i: $(date)"; i=$((i+3)); sleep 3; done']
```

```bash
kubectl apply -f counter.yaml
kubectl logs counter
# Defaulted container "count" out of: count, count-by-three
```

`kubectl logs` yalnızca pod container'larının loglarını okur, bu yüzden nesne türü yazmanız gerekmez. Birden çok container varsa **listede ilk sıradaki container** varsayılan olarak seçilir (çünkü önce o tanımlanmış ve önce o oluşturulmuştur). Diğer seçenekler:

```bash
kubectl logs counter -c count-by-three     # belirli bir container
kubectl logs counter --all-containers      # tüm container'lar birlikte
kubectl logs counter -c count -f           # follow: canlı akış
kubectl logs counter --since=10s           # son 10 saniyenin logları
```

Henüz başlamamış bir container'ın logunu istemek hata verir (çalışan container yok). Böyle bir durumda container'ın neden başlamadığını görmek için `kubectl describe pod <ad>` kullanın.

### Logların geçiciliği

Loglar node üzerinde saklanır: pod'un bulunduğu node'da `/var/log/pods/` dizininde (root korumalı, `sudo` gerekir) `<namespace>_<pod-adı>_<uid>` biçiminde bir dizin ve onun altında **her container için bir alt dizin** (`count/`, `count-by-three/`) ve log dosyaları bulunur.

**Pod silindiğinde pod kendi arkasını toplar ve tüm logları da silinir.** kubelet periyodik olarak (cluster'a göre yaklaşık her 60 saniyede) temizlik yapar; videodaki denemede dizin ~45 saniye içinde kayboldu. Bu yüzden kalıcı loglama için genellikle **üçüncü parti log çözümleri** kullanılır.

!!! example "Tipik bir hata ayıklama akışı"
    1. `kubectl get pods` → STATUS ve RESTARTS'a bak.
    2. `kubectl describe pod <ad>` → en alttaki **Events**.
    3. Events bir şey söylemiyorsa (ör. container başlayıp `BackOff` ile çöküyorsa) → `kubectl logs <ad>` ile uygulamanın kendi hata mesajına bak.
    4. Gerekirse `kubectl exec -it <ad> -- sh` ile içeri girip incele.
