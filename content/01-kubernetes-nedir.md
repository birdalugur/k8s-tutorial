# Kubernetes Nedir ve Neden Var?

Kubernetes, çoğu zaman "teknolojideki en zor konu" diye anılır. Oysa çoğunlukla **tersten** öğretildiği için zor görünür: önce bütün parçalar gösterilir, o parçaların çözdüğü problemler ise sonra. Bu bölümde sırayı düzeltiyoruz: önce problemleri koyacağız, Kubernetes bileşenleri kendiliğinden anlam kazanacak.

<!--TOC-->

## Container'lara kısa bir tekrar

Kubernetes container'ları yönetir; bu yüzden önce container'ı netleştirelim.

- **Container image**: Uygulamanın kodu, bağımlı olduğu kütüphaneler ve uygulamayı başlatan komutun bir araya paketlenmiş hâlidir. Bir **şablon** ya da tarif gibi düşünün.
- **Container**: Bir image'ın **çalışan kopyasıdır**. Aynı image'ı iki kez başlatırsanız, her birinin kendi dosyaları olan iki ayrı container elde edersiniz.
- Container'lar, uygulamanızı ihtiyaç duyduğu her şeyle birlikte paketlediği için **her yerde aynı davranır**: dizüstü bilgisayarınızda, bir sunucuda ya da bulutta. ("Benim makinemde çalışıyordu" — "O zaman makineni de gönderelim" esprisinin cevabı tam olarak budur.)
- Container'lar **kolay başlatılır, kolay değiştirilir ve ölçeklenebilir**: aynı container'dan istediğiniz kadar kopya çalıştırabilirsiniz.
- Image'lar bir yerden gelmelidir: bu depolara **registry** denir (ör. Docker Hub).

Container'lar özellikle **microservices** mimarisi için idealdir: her küçük ve bağımsız servis, kodu ve bağımlılıklarıyla kendi izole ortamında (container'ında) çalışır. Microservices yaygınlaştıkça uygulamalar **yüzlerce, hatta binlerce container'dan** oluşmaya başladı. Bu kadar container'ı farklı ortamlarda betikler ve el yapımı araçlarla yönetmek çok karmaşık, bazen de imkânsız hâle geldi. **Container orchestration** araçlarına ihtiyaç tam olarak buradan doğdu.

!!! note "Önemli ayrım"
    Kubernetes container'ları **önceden var olan image'lardan** başlatır. Uygulamanızı yazmaz, image'ınızı da build etmez. Image'ı siz (veya CI pipeline'ınız) üretirsiniz; Kubernetes onu çalıştırır ve yönetir.

## Kubernetes'siz dünyada problemler

Uygulamanızın tek bir sunucuda, bir container içinde çalıştığını düşünün. Şimdi bilerek bozalım:

**Problem 1 — Container çöküyor.** Container gece 03:00'te çöküyor ve kimse uyanık değil. Uygulamanız saatlerce kapalı kalıyor, kimse erişemiyor. İstediğimiz şey: çöküşü fark edip container'ı **otomatik olarak yeniden başlatan** bir gözcü.

**Problem 2 — Uygulama popüler oluyor.** Tek bir container tüm trafiği kaldıramıyor; kullanıcılar için uygulama yavaşlıyor veya erişilemez hâle geliyor. İstediğimiz şey: örneğin 10 kopyanın çalışması ve kullanıcı isteklerinin bunlara **eşit dağıtılması**; trafik gece düştüğünde ise gereksiz kopyalara para ödememek için **geri ölçeklemek (scale down)**.

![Problem 2: Uygulama popüler olunca tek container yetmez; kullanıcılar için uygulama yavaşlar veya erişilemez olur.](../assets/frames/v1-sorun-olcekleme.jpg "Kaynak: Video 1 — TechWorld with Nana, “Kubernetes Simply Explained”, 01:12")

**Problem 3 — Artık tek sunucu yok.** Birden çok replika, veritabanları ve diğer servisler için bir grup sunucuya, yani bir **cluster**'a ihtiyacınız var. Hangi container'ın hangi sunucuda çalışacağına elle karar vermek istemezsiniz. Sadece şunu söylemek istersiniz: *"Uygulamamın 10 sağlıklı kopyası bir yerlerde çalışsın; hangi sunucu olduğu umurumda değil ama hepsi tek sunucuya yığılmasın."* Yerleştirmeyi bir başkası çözmeli.

Container'ları tek bir **virtual machine** (VM) üzerinde elle yönetmenin klasik felaket senaryoları da bunları tamamlar:

1. **Host makinenin kaynakları biter**: VM'de yeni container'a yer kalmaz, container'lar büyüyemez, ölçeklenemez.
2. **Ölen container'lar fark edilmez**: Etrafından dolanmanın yolları var ama epey uğraş gerektirir.
3. **VM'in kendisi ölür**: Tüm container'lar onunla birlikte gider ve onları geri getirecek hiçbir mekanizma yoktur.
4. **Ağ adresleri değişir**: Veritabanı container'ı başka bir makinede yeniden başlatılırsa, uygulamanın her kopyasının veritabanının **yeni ağ adresini** öğrenmesi gerekir.

## Kubernetes'in tanımı ve sundukları

**Kubernetes**, ilk olarak Google tarafından geliştirilmiş, açık kaynaklı bir **container orchestration** framework'üdür. Docker veya başka bir teknolojiyle oluşturulmuş container'lardan meydana gelen — yüzlerce, binlerce container'lık — uygulamaları; fiziksel makineler, sanal makineler, bulut ortamları ve hatta **hibrit** ortamlarda yönetmenize yardım eder. Kısaca: Kubernetes, uygulamanızın **doğru sayıda sağlıklı kopyasını birçok makine üzerinde çalışır tutan bir yöneticidir**; böylece gece 03:00'te başında beklemeniz gerekmez.

Bir orchestration aracının garanti ettiği üç temel özellik:

| Özellik | Anlamı |
|---|---|
| **High availability** (yüksek erişilebilirlik) | Uygulamanın kesinti yaşamaması, kullanıcıların her zaman erişebilmesi. |
| **Scalability** (ölçeklenebilirlik) | Yüksek performans: uygulama hızlı yüklenir, kullanıcılar hızlı yanıt alır; yük artınca kopya eklenir, azalınca çıkarılır. |
| **Disaster recovery** (felaket kurtarma) | Altyapıda bir sorun olduğunda (veri kaybı, sunucuların bozulması) sistemin en son duruma geri getirilebilmesi için mekanizmalar. |

Yukarıdaki problemlerin karşılığı da şudur: Kubernetes çöken container'ları **yeniden başlatır**, kopya sayısını **ölçekler** ve container'ların hangi sunucuya yerleşeceğine **kendisi karar verir**.

## Desired state ve reconciliation: Kubernetes'in kalbi

Kubernetes'teki bütün "korkutucu" terimler aslında somut bir şeye karşılık gelir:

- Container'larınız **pod**'ların içinde çalışır. Pod, Kubernetes'in en küçük birimidir; genellikle tek bir container barındırır.
- Pod'lar **node**'lar üzerinde çalışır. Node'lar sunuculardır (fiziksel ya da sanal).
- Pod'ları asla elle tek tek yönetmezsiniz. Bunun yerine **control plane**'e ne istediğinizi söylersiniz: *"Bu uygulamanın 10 kopyası şu makinelerde bir yerlerde çalışsın."*

Bu "istenen durum" tanımına **desired state** denir.

![Kullanıcı desired state'i (10 kopya) tanımlar ve control plane'e iletir; control plane pod'ları node'lara yerleştirir.](../assets/frames/v1-desired-state.jpg "Kaynak: Video 1 — TechWorld with Nana, “Kubernetes Simply Explained”, 02:56")

Kubernetes'in çalışma biçiminin merkezindeki tek fikir şudur: **Kubernetes gerçekliği sürekli olarak sizin istediğiniz durumla karşılaştırır ve aradaki farkı otomatik olarak kapatır.**

- Bir pod öldü, 10 yerine 9 pod var → Kubernetes bir tane daha başlatır.
- 10 istediniz ama 12 tane var → fazladan iki tanesini kaldırır.
- Daha meşgul bir dizin uygulaması için iki kopya istediniz, bir tane çalışıyor → "iki istendi, bir çalışıyor" farkı, Kubernetes'in harekete geçtiği şeydir; ikinci kopyayı başlatır ve sayılar her saptığında yeniden ikiye doğru çalışır.

İstediğinizle çalışanı karşılaştıran ve farkı kapatan bu döngü **hiç durmaz**. Teknik adı **reconciliation**'dır. Bu döngüyü çalıştıran Kubernetes koduna **controller** denir (ayrıntılar [Mimari bölümünde](02-mimari.html)).

![Desired state (10) ile gerçeklik (10) eşitlendiğinde reconciliation döngüsü dengeyi korur; bir pod ölürse fark yeniden kapatılır.](../assets/frames/v1-reconciliation.jpg "Kaynak: Video 1 — TechWorld with Nana, “Kubernetes Simply Explained”, 03:30")

```mermaid
flowchart LR
  U([Siz: YAML ile desired state<br/>ör. replicas: 10]) --> API[Control plane<br/>desired state'i saklar]
  API --> C{Controller<br/>karşılaştırır}
  C -- "Gerçek < İstenen<br/>(9 &lt; 10)" --> ADD[Yeni pod başlat]
  C -- "Gerçek > İstenen<br/>(12 &gt; 10)" --> DEL[Fazla pod'u kaldır]
  C -- "Eşit" --> OK[Hiçbir şey yapma]
  ADD --> OBS[Gerçek durumu gözlemle]
  DEL --> OBS
  OK --> OBS
  OBS --> C
```

!!! tip "Bütün Kubernetes bundan ibaret"
    İleride öğreneceğiniz her şey — service'ler, deployment'lar, tüm o YAML yapılandırmaları — **Kubernetes'e ne istediğinizi söylemenin farklı yollarıdır**. Dünyanın nasıl olmasını istediğinizi tarif edersiniz, Kubernetes gerçekliği buna uydurmak ve öyle tutmak için gereken işi otomatik olarak yapar. Bu yaklaşıma **declarative** (bildirimsel) yönetim denir.

## Kubernetes ne zaman değer, ne zaman değmez?

Koordinasyonun bir bedeli vardır: bir cluster kurulması, güncellenmesi, güvenliğinin sağlanması ve izlenmesi gereken **ek yazılım** demektir.

- **Küçük bir uygulama** tek bir virtual machine (yazılımla oluşturulmuş bir bilgisayar) üzerinde daha basit çalışabilir.
- Bir bulut sağlayıcının **managed application service**'i (yönetilen uygulama servisi) container'ınızı sizin yerinize çalıştırır: daha da az iş, ama daha az kontrol.
- **Kubernetes, birçok container birden çok makinede çalıştığında ve sık değiştiğinde** kendini amorti eder.

Kubernetes'in **yapmadıkları** da önemlidir:

- Kodunuzdaki **hataları düzeltmez**.
- Veritabanınızın **yedeğini almaz**. Veri kalıcılığı ve yedekleme sizin sorumluluğunuzdadır (bkz. [Volume ve Kalıcı Depolama](12-volume-kalici-depolama.html)).
- Image'larınızı build etmez.

## Bu rehberin yol haritası

Sonraki bölümlerde, sade bir örnek üzerinden ilerleyeceğiz: bir **web uygulaması** (örneğin bir ekip dizini ya da Mongo Express) ve onun verisini tutan bir **MongoDB** veritabanı. Her biri kendi container'ında çalışır. Şu üç soru rehber boyunca bize eşlik edecek:

1. Container'lar değiştirildiğinde (silindiğinde, çöktüğünde) **uygulama nasıl geri gelir?**
2. Pod'lar sürekli yeni adlar ve IP adresleri alırken **ona nasıl erişmeye devam ederiz?**
3. Veritabanı container'ı değiştiğinde **verimize ne olur?**

Bu sorulara verilen cevaplar sırasıyla **Deployment/ReplicaSet**, **Service** ve **PersistentVolumeClaim** olacak. Önce cluster'ın nasıl organize edildiğine bakalım.
