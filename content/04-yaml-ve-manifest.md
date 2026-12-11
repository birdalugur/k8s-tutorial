# YAML ve Manifest Anatomisi

Kubernetes'e ne istediğinizi çoğunlukla **manifest** adı verilen YAML dosyalarıyla söylersiniz. Bir manifest, kahve dükkânının uygulamasından sipariş vermeye benzer: "yulaf sütlü olsun, şu sos olsun, üstte biraz boşluk kalsın" der gibi, **ne istediğinizi ve nasıl bir araya getirilmesini istediğinizi** yazarsınız. Bu bölümde önce YAML söz dizimini, sonra her manifestin ortak iskeletini ve Kubernetes API sürümlerini öğreneceğiz.

<!--TOC-->

## YAML temelleri

**YAML**, insan gözüyle okunabilir olmayı hedefleyen düz metin bir formattır. Bilmeniz gereken iki temel veri tipi vardır.

### Listeler (lists / sequences)

Market listesi gibi düşünün. Virgülle ayırmak yerine YAML'da **her öğenin başına bir tire (`-`)** konur:

```yaml
- eggs
- bread
- broccoli
- ice cream
```

### Sözlükler (dictionaries / mappings)

**Key-value** çiftleridir; **iki nokta üst üste** (`:`) key'i value'dan ayırır. Listelerin aksine **sıra önemli değildir**. Value'lar metin, sayı veya boolean olabilir:

```yaml
flavor: chocolate
brand: Hershey's
expiration: 2025-06-30
lactose_free: true
calories: 1000
```

### İç içe yapı ve girinti

Asıl güç (ve zorluk) bu yapılar iç içe girdiğinde başlar. Yukarıdaki alanların hepsi dondurmamızı tarif ediyorsa, `ice_cream` key'inin value'su bu alanların tamamıdır. Bunu **girintiyle** ifade ederiz. **YAML'da girinti hayati önem taşır ve sahipliği (ownership) belirtir.**

```yaml
ice_cream:
  flavor: chocolate
  brand: Hershey's
  expiration: 2025-06-30
  toppings:          # ice_cream'in altındaki başka bir key
    - sprinkles      # toppings'in value'su bir liste
    - fudge
    - cherry
    - whipped cream
```

Kurallar:

- Key, iki nokta, ardından value.
- **Girinti**, neyin neyin içinde olduğunu gösterir (Tab değil, boşluk kullanın).
- **Tire**, bir listenin öğesini başlatır.
- **Boşluklar önemlidir**: tek bir yanlış girinti, bir satırın neye ait olduğunu değiştirir ve dosyayı geçersiz kılar.
- Üç tire (`---`) aynı dosyada **birden çok YAML belgesini** birbirinden ayırır. Böylece örneğin bir Deployment ile onun Service'ini tek dosyada tutabilirsiniz.

!!! tip "Pratik ipuçları"
    - 200 satırlık uzun bir yapılandırmada girinti hatasını bulmak için çevrim içi bir **YAML validator** kullanabilirsiniz.
    - Notepad++/VS Code gibi editörlerdeki katlama (collapse) düğmeleri, hangi verinin hangi key'e ait olduğunu görsel olarak gösterir.
    - Manifestlerdeki **her girinti ve tire bir nedenle oradadır**.

## Her manifestin iskeleti

YAML ile Kubernetes nesnelerini tarif eden dosyaya **manifest** (veya "Kubernetes configuration file") denir. Uzun ve korkutucu görünenler dâhil **tüm manifestler aynı şekilde çalışır**; birini öğrendiğinizde diğerleri de anlam kazanır.

![Her yapılandırma dosyasının parçaları: en üstte apiVersion ve kind, ardından metadata ve specification. Deployment için apiVersion apps/v1, Service için v1.](../assets/frames/v4-config-dosyasi-3-parca.jpg "Kaynak: Video 4 — TechWorld with Nana, “Kubernetes Tutorial for Beginners”, 1:03:30")

```yaml
apiVersion: v1          # Bu nesne türünü tanımlayan API grubunun/sürümünün adı
kind: Pod               # Nesnenin türü (büyük/küçük harf duyarlı!)
metadata:               # Nesneyi tanımlayan bilgiler
  name: nginx
  namespace: default    # (opsiyonel) hangi namespace
  labels:               # (opsiyonel) etiketler
    app: nginx
spec:                   # specification: desired state, "siparişiniz"
  containers:
  - name: nginx
    image: nginx:1.14.2
    ports:
    - containerPort: 80
```

| Alan | Açıklama |
|---|---|
| `apiVersion` | Bu `kind`'ı tanımlayan Kubernetes API parçası. Her bileşenin farklı bir API sürümü vardır; bakmanız gerekir (Pod/Service/ConfigMap/Secret için `v1`, Deployment/StatefulSet için `apps/v1`, Ingress/NetworkPolicy için `networking.k8s.io/v1`). |
| `kind` | Nesne türü: `Pod`, `Deployment`, `Service`… **Büyük/küçük harf duyarlıdır**: `pod` yazarsanız büyük sorun çıkar. CamelCase önemlidir (`ConfigMap`, `configMapKeyRef`, `PersistentVolumeClaim`). |
| `metadata` | Nesnenin kimliği: `name`, `namespace`; ileride `labels` ve `annotations` da buraya girer. Girintiye dikkat: `metadata` altına girintili olan her şey ona aittir. |
| `spec` | *Specification*'ın kısaltması; **desired state**. İçindeki alanlar `kind`'a özgüdür: Deployment'ın kendi alanları, Service'in kendi alanları vardır. (ConfigMap ve Secret gibi bazı nesnelerde `spec` yerine `data` bulunur.) |
| `status` | **Siz yazmazsınız.** Cluster tarafından otomatik eklenir ve sürekli güncellenir (aşağıda). |

Pod `spec`'indeki `containers` alanının tireyle başladığına dikkat edin: tire liste öğesi demektir, yani bir pod'a **birden çok container** koyabilirsiniz. `ports` için de aynısı geçerlidir.

!!! warning "En dikkat edilmesi gereken alan: image"
    Image adında yapacağınız bir yazım hatası (ör. `ngnix`) Kubernetes'in image'ı bulamamasına ve pod'un hata vermesine yol açar. Herkesin başına gelir; önceden uyarılan önceden silahlanmış sayılır.

!!! tip "Manifestleri sıfırdan yazmayın"
    Özellikle başlangıçta manifestleri **doğrudan kaynağından** alın: `kubernetes.io` dokümantasyonunda aradığınız nesneyi (ör. "pods") aratın; sayfalarda her kullanım şekli için hazır manifestler ve açıklamalar bulunur. Sınavda da en çok zaman kazandıran yöntem budur. Ayrıca `kubectl explain pod.spec.containers` gibi komutlar alanların anlamını terminalde gösterir.

## spec ve status: istenen ve gerçek

Her yapılandırmanın üçüncü parçası olan **status**, Kubernetes tarafından otomatik üretilir. Kubernetes **desired state** (spec) ile **actual state**'i (status) sürekli karşılaştırır; eşleşmiyorsa düzeltilecek bir şey olduğunu bilir ve düzeltmeye çalışır. Bu, Kubernetes'in **self-healing** özelliğinin temelidir.

Örneğin `replicas: 2` dediniz; status bir noktada yalnızca bir replikanın çalıştığını gösterirse Kubernetes spec ile karşılaştırır ve bir replika daha oluşturur.

**Status bilgisi nereden gelir?** Cluster'ın beyni **etcd**'den. etcd her an her bileşenin güncel durumunu tutar.

- `kubectl apply` bir nesneyi **created** olarak raporladığında bu yalnızca API server'ın onu **kabul edip sakladığı** anlamına gelir: bir istek, hazır bir uygulama değil.
- Siz spec'i (istenen tarafı) yazarsınız; cluster status'u (çalışan tarafı) yazar. Bir Deployment'ın status'u hazır replikalarını sayar ve oluşturulduğu anda bu sayı **sıfırdır**.

Status'u görmek için nesnenin cluster'daki güncel hâlini YAML olarak alabilirsiniz:

```bash
kubectl get deployment nginx-deployment -o yaml > nginx-deployment-result.yaml
```

Bu dosyada sizin yazmadığınız birçok alan görürsünüz: `status` bölümü (kaç replika çalışıyor, durumları), `metadata`'ya eklenen `creationTimestamp`, `uid` gibi alanlar ve `spec`'e eklenen varsayılan değerler. Status bölümü hata ayıklarken de işe yarar.

!!! note "Mevcut bir nesneyi kopyalarken"
    Böyle bir çıktıyı (ör. otomatik betiklerle) başka bir deployment oluşturmak için şablon olarak kullanacaksanız, önce bu **otomatik üretilmiş alanları temizlemeniz** gerekir.

## Manifestleri nerede saklamalı?

Yaygın uygulama, yapılandırma dosyalarını **uygulama kodunuzla birlikte** saklamaktır; çünkü deployment ve service uygulamanıza uygulanacaktır. Bu, **Infrastructure as Code** yaklaşımının parçasıdır. Alternatif olarak yalnızca yapılandırma dosyaları için ayrı bir Git deposu da tutabilirsiniz. Yapılandırmaları Git'te tutmak size **hangi kaynakları oluşturduğunuzun geçmişini** de verir.

## Imperative ve declarative yönetim

| Yaklaşım | Örnek | Ne zaman? |
|---|---|---|
| **Imperative** (komutla) | `kubectl run nginx --image=nginx`, `kubectl create deployment ...`, `kubectl create namespace demo` | Hızlı denemeler, sınavlar. Ama yapılandırılacak çok şey olduğunda tüm seçenekleri komut satırına yazmak pratik değildir. |
| **Declarative** (dosyayla) | `kubectl apply -f nginx-deployment.yaml` | Gerçek projeler. Tüm yapılandırma bir dosyada toplanır ve kubectl'e "bu dosyayı uygula" denir. |

`kubectl apply -f <dosya>` (f = file) dosyadaki durumu cluster'a **uygular**:

- Nesne **yoksa oluşturur** (`created`).
- Nesne **varsa günceller** (`configured`). Kubernetes, nesnenin zaten var olduğunu algılar ve yenisini oluşturmak yerine günceller.
- Değişiklik yoksa `unchanged` der.

`kubectl create -f` ise yalnızca oluşturur; nesne varsa hata verir. Bu yüzden `apply` daha sık kullanılır ve Kubernetes'i **declarative** yapan da budur. Aynı dosyayla silmek için `kubectl delete -f <dosya>` kullanılır.

## API sürümleri ve deprecation

Kubernetes'te tek bir API yoktur; her biri farklı nesne türlerini yapılandırmak için tasarlanmış **birçok API** vardır. `v1` en eski ve en "ilkel" çekirdek API'dir ve pod oluşturmada yetkindir. `apiVersion` değerini doğru yazmazsanız *"bu API sürümü bu nesne türünü desteklemiyor"* türünden bir hata alırsınız.

Şu senaryoyu hayal edin: Dün çalışan bir manifest vardı. Bugün daha yeni bir Kubernetes sürümüyle yeni bir cluster kurdunuz ve manifest artık çalışmıyor:

```text
error: resource mapping not found for name: "nginx" namespace: "" from "pod.yaml":
no matches for kind "Pod" in version "honkabonka"
```

(Elbette `honkabonka` diye bir API sürümü yok; ama mesajın anlamı gerçek.) Neden? **Kubernetes'i yükselttiğinizde yükselttiğiniz şey aslında API'leridir**: farklı kaynak türlerini tanıma, yapılandırma ve yönetme yetenekleri değişir. Bunun sonuçları:

- Bir nesnenin `apiVersion`'ı değişebilir. Örneğin **Deprecated API Migration Guide**'a göre **1.32** sürümünde *flow control* kaynakları (`FlowSchema`, `PriorityLevelConfiguration`) için `flowcontrol.apiserver.k8s.io/v1beta3` kaldırıldı, `v1` kullanılmalı.
- Alanların anlamı veya varsayılan değeri değişebilir. Aynı rehber nokta notasyonuyla (`spec.limited.nominalConcurrencyShares`) bir alanın varsayılan değerinin değiştiğini belirtir.
- Bazı alanlar eklenir, bazıları kaldırılır.

!!! tip
    Cluster yükseltmesinden önce manifestlerinizi **Deprecated API Migration Guide** ile karşılaştırın. Herkes cluster yükseltmekten nefret eder; ama bu kontrol işi çok kolaylaştırır. Cluster'ınızın desteklediği sürümleri görmek için `kubectl api-versions` ve `kubectl api-resources` komutlarını kullanabilirsiniz.
