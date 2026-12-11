# Helm: Kubernetes'in Paket Yöneticisi

Helm sürümden sürüme çok değişir. Bu yüzden temel ortak ilkeleri ve daha da önemlisi **ne zaman ve neden** Helm kullandığımızı anlamak, hangi sürümü seçerseniz seçin pratikte kullanmayı kolaylaştırır. Bu bölümde Helm ve Helm chart'larını, nasıl ve hangi senaryolarda kullanıldıklarını ve Tiller'ın ne olduğunu ele alıyoruz.

<!--TOC-->

## Helm nedir?

Helm'in birkaç ana özelliği vardır. Birincisi: **Kubernetes için bir paket yöneticisi**dir. Onu Kubernetes'in `apt`'si, `yum`'u veya `Homebrew`'u olarak düşünebilirsiniz: Kubernetes YAML dosyası koleksiyonlarını **paketlemenin** ve bunları **public ve private registry'lerde dağıtmanın** pratik bir yolu.

## Helm chart: YAML dosyası paketi

Uygulamanızı Kubernetes cluster'ına dağıttınız ve uygulamanızın loglarını toplamak için ek olarak **Elasticsearch** dağıtmak istiyorsunuz. Elastic Stack'i dağıtmak için birkaç Kubernetes bileşenine ihtiyacınız olur:

- Veritabanları gibi stateful uygulamalar için bir **StatefulSet**,
- Harici yapılandırma için bir **ConfigMap**,
- Kimlik bilgileri ve gizli verilerin saklandığı bir **Secret**,
- İlgili **izinleriyle** bir Kubernetes kullanıcısı,
- Birkaç **Service**.

Bu dosyaların hepsini internette tek tek arayarak elle oluşturmak sıkıcı bir iş olurdu; tüm YAML dosyalarını toplayıp test edip denemek zaman alırdı. Elastic Stack dağıtımı tüm cluster'larda hemen hemen standart olduğundan başkaları da muhtemelen aynı süreçten geçecekti. Bu yüzden birinin bu YAML dosyalarını **bir kez** oluşturup paketleyip bir yerde erişilebilir kılması çok mantıklıydı. **Bu YAML dosyası paketine Helm chart denir.**

- Helm ile **kendi chart'larınızı** oluşturup bir **Helm repository**'ye push ederek başkalarının kullanımına açabilirsiniz.
- Ya da başkalarının farklı repository'lere push ettiği **mevcut chart'ları** indirip kullanabilirsiniz.
- Veritabanı uygulamaları (Elasticsearch, MongoDB, MySQL) veya izleme uygulamaları (Prometheus) gibi karmaşık kurulumlu yaygın dağıtımların hepsinin bir Helm repository'de chart'ı vardır. Basit bir `helm install <chart-adı>` komutuyla başkasının yaptığı yapılandırmayı ek çaba olmadan yeniden kullanırsınız; bazen o "başkası", uygulamayı yaratan şirketin kendisidir.

Chart paylaşımı işlevi, Helm'in alternatiflerine göre bu kadar popüler olmasının nedenlerinden biridir.

```bash
helm search hub elasticsearch      # public chart'larda ara (Artifact Hub; eski adı Helm Hub)
helm repo add bitnami https://charts.bitnami.com/bitnami
helm search repo mongodb
helm install my-mongo bitnami/mongodb
```

Public registry'lerin yanında **private registry**'ler de vardır: şirketler chart oluşturmaya başladıklarında bunları kuruluş içinde (herkese açık olmadan) dağıtmak istediler; bunun için private Helm chart repository olarak kullanılan birkaç araç vardır.

## Templating engine

Helm'in ikinci işlevi bir **templating engine** olmasıdır. Birden çok mikroservisten oluşan bir uygulama düşünün; her mikroservisin Deployment ve Service'i hemen hemen aynıdır, tek fark uygulama adı ve sürümü ya da Docker image adı ve tag'idir. Helm olmadan her mikroservis için ayrı YAML dosyaları yazardınız; aralarındaki fark yalnızca birkaç satır.

Helm ile tüm mikroservisler için **ortak bir blueprint** tanımlarsınız; dinamik olan (değişecek) değerleri **placeholder**'larla değiştirirsiniz. Bu bir **template dosyası** olur: standart YAML, ama bazı yerlerde değer yerine harici yapılandırmadan değer alan bir söz dizimi bulunur:

```yaml
# templates/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ .Values.name }}
spec:
  template:
    spec:
      containers:
      - name: {{ .Values.container.name }}
        image: {{ .Values.container.image }}
        ports:
        - containerPort: {{ .Values.container.port }}
```

```yaml
# values.yaml
name: my-app
container:
  name: my-app-container
  image: my-app-image
  port: 9001
```

**`.Values`**, `values.yaml` dosyasıyla ve komut satırında `--set` bayrağıyla sağlanan değerlere göre oluşturulan bir **nesnedir**. Hangi yolla tanımlanırsa tanımlansın bu ek değerler birleştirilip `.Values` nesnesine konur; template dosyalarında değerleri oradan alırsınız. Artık her mikroservis için ayrı YAML yerine **tek bir dosyanız** olur ve değerleri dinamik olarak değiştirirsiniz.

Bu özellikle **CI/CD** için pratiktir: build pipeline'ınızda template YAML dosyalarını kullanıp değerleri dağıtımdan önce anında değiştirebilirsiniz.

## Aynı uygulamayı farklı ortamlara dağıtmak

Paket yöneticisi ve templating engine özelliklerinin birlikte işe yaradığı bir başka senaryo: aynı uygulama setini **farklı Kubernetes cluster'larına** dağıtmak. Mikroservis uygulamanızı **development, staging ve production** cluster'larına dağıtmak istediğinizi düşünün. Her cluster'a YAML dosyalarını tek tek dağıtmak yerine, o dağıtımın ihtiyaç duyduğu tüm YAML dosyalarını içeren **kendi uygulama chart'ınızı** paketleyip aynı uygulamayı farklı ortamlara **tek bir komutla** yeniden dağıtabilirsiniz.

## Chart yapısı

Bir chart tipik olarak şu dizin yapısından oluşur:

```text
mychart/              ← en üst seviye: chart'ın adı
├── Chart.yaml        ← chart hakkında meta bilgiler: ad, sürüm, bağımlılık listesi vb.
├── values.yaml       ← template dosyaları için değerler (varsayılanlar, sonradan ezilebilir)
├── charts/           ← chart bağımlılıkları (bu chart başka chart'lara bağlıysa)
├── templates/        ← template dosyaları
├── README.md         ← (isteğe bağlı)
└── LICENSE           ← (isteğe bağlı)
```

`helm install` komutunu çalıştırdığınızda `templates/` içindeki template dosyaları `values.yaml`'daki değerlerle doldurulur ve Kubernetes'e dağıtılabilen **geçerli Kubernetes manifestleri** üretilir.

![Helm chart'ının bileşenleri ve values birleştirme akışı](../assets/diagrams/helm-chart.svg "Özel diyagram")

## Değerleri ezmek (override)

`values.yaml`'da (varsayılan değer yapılandırması) `imageName`, `port` ve `version` olmak üzere üç değer olduğunu düşünelim. Bu varsayılanlar birkaç yolla ezilebilir:

![values.yaml varsayılanları (imageName: myapp, port: 8080, version: 1.0.0) my-values.yaml'daki version: 2.0.0 ile birleşir; sonuç .Values nesnesidir.](../assets/frames/v4-helm-values.jpg "Kaynak: Video 4 — TechWorld with Nana, “Kubernetes Tutorial for Beginners”, 2:35:30")

```bash
# 1) Alternatif bir values dosyası ile (-f / --values)
helm install --values=my-values.yaml <chart-adı>

# 2) Komut satırında tek tek değerlerle
helm install --set version=2.0.0 <chart-adı>
```

`my-values.yaml` içinde değerlerden birini ezebilir, hatta yeni öznitelikler ekleyebilirsiniz. İkisi **birleştirilir (merge)**: sonuçtaki `.Values` nesnesinde `imageName` ve `port` `values.yaml`'dan, `version` ise sizin dosyanızdan gelir. Değerleri komut satırında vermek de mümkündür ama hepsini dosyalarda saklamak elbette daha düzenli ve yönetilebilirdir.

## Release yönetimi ve Helm 2 / Helm 3 farkı

Helm'in bir diğer özelliği **release management**'tır. Burada Helm sürüm 2 ve 3 arasındaki farka değinmek önemlidir.

**Helm 2**'de kurulum iki parçadan oluşuyordu: **Helm client** ve **Tiller** adlı sunucu. `helm install mychart` ile bir chart dağıttığınızda Helm client YAML dosyalarını Kubernetes cluster'ı içinde çalışan (çalışması gereken) Tiller'a gönderirdi; Tiller bu istekleri yürütüp cluster içinde bileşenleri oluştururdu.

Bu mimari ek bir değerli özellik sunuyordu: Siz bir dağıtım oluşturduğunuzda veya değiştirdiğinizde Tiller, client'ın gönderdiği her yapılandırmanın bir kopyasını gelecekte başvurmak üzere saklar ve **chart çalıştırmalarının bir geçmişini** oluşturur:

![Release yönetimi: tüm chart çalıştırmaları revizyon olarak izlenir (1: chart kuruldu, 2: v1.0.0'a yükseltildi, 3: 1'e geri alındı). Değişiklikler yeni bir dağıtım oluşturmak yerine mevcut dağıtıma uygulanır.](../assets/frames/v4-helm-release.jpg "Kaynak: Video 4 — TechWorld with Nana, “Kubernetes Tutorial for Beginners”, 2:37:30")

```bash
helm upgrade <release-adı> <chart-adı>    # değişiklikler mevcut dağıtıma uygulanır (silip yeniden oluşturmaz)
helm rollback <release-adı> 1             # yükseltme ters giderse önceki revizyona dön
helm history <release-adı>                # chart çalıştırma geçmişi (revizyonlar)
```

Yükseltme ters giderse (bazı YAML dosyaları hatalıysa veya yapılandırma yanlışsa) `helm rollback` ile geri alabilirsiniz; bunların hepsi bu çalıştırma geçmişi sayesinde mümkündür.

!!! danger "Tiller neden kaldırıldı?"
    Bu kurulumun büyük bir dezavantajı vardı: Tiller'ın Kubernetes cluster'ı içinde **çok fazla gücü** vardı. Bileşen oluşturabiliyor, güncelleyebiliyor, silebiliyordu; çok fazla izne sahipti ve bu onu **büyük bir güvenlik sorunu** yapıyordu. Bu, **Helm 3'te Tiller'ın tamamen kaldırılmasının** nedenlerinden biriydi; Helm artık basit bir **Helm binary**'sidir. Pek çok kişi Tiller'ı duyduğu için belirtmek önemli: Helm 3 dağıttığınızda Tiller'ın olmamasına şaşırmayın. Release geçmişi ve `upgrade`/`rollback` Helm 3'te de çalışır (geçmiş artık cluster'da Secret olarak saklanır).
