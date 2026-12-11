# Probe'lar: Liveness ve Readiness

Kubernetes'in tamamı nihayetinde container'ları sağlıklı tutmaya hizmet eder. **Probe**'lar, tek tek pod'larınızın — dolayısıyla container'larınızın — üzerine koyduğunuz, belirli davranışları gözetleyen ve zorlayan **bekçi köpekleridir**.

<!--TOC-->

## Running ile Ready aynı şey değildir

Yeni bir uygulama pod'unun, MongoDB hâlâ açılırken başladığını düşünün. Container'ı ayakta, dolayısıyla pod'un durumu **Running** diyor; ama bu sırada gelen bir kayıt sorgusu başarısız olur.

- **Running**: Container başladı.
- **Ready**: Pod trafiği gerçekten **karşılayabiliyor** — ayrı bir koşuldur.

Ek bilgi verilmezse Kubernetes başlamış bir container'ı **hazır** kabul eder. Bunu düzeltmek için probe'lar kullanılır.

## Probe nasıl çalışır?

Probe'u bir container'a koyduğunuzda, probe (kubelet tarafından çalıştırılan bir kontrol) container'ı her birkaç saniyede bir **dürter**: "İyi misin?" Container da "Evet!" diye yanıt verir. Bu sonsuza kadar tekrar eder. Herkesin bilmesi gereken iki tür vardır:

| | **Liveness probe** | **Readiness probe** |
|---|---|---|
| Başarısız olunca anlamı | "Öldü!" | "Henüz hazır değil!" |
| Ne yapar? | Belirlenen sayıda **ardışık** başarısızlıktan sonra container'ı **öldürür** (kubelet onu yeniden başlatır). "Kapatıp açmak" IT'nin köklü sorun giderme tekniğidir; bazen tam olarak gereken budur. | Container'ı **öldürmez**. Pod'u, diğer pod'ların/kaynakların onunla iletişim kurmasını sağlayan ayarlardan (Service'in hazır endpoint'leri, load balancer) **çıkarır**; trafik göndermez. Probe yeniden başarılı olunca trafik geri gelir. |
| Benzetme | Sert müdahale | "Nazik ebeveyn": *"Küçük Timmy henüz uyanıp güne hazır değil, herkes onu rahat bıraksın."* |

![Readiness ile liveness farkı: liveness başarısızsa container ölmüştür; readiness başarısızsa pod hazır olana kadar load balancer'a eklenmez (yeni açılan pod3 gibi).](../assets/frames/v3-readiness-vs-liveness.jpg "Kaynak: Video 3 — Alta3 Research, “Kubernetes Zero to Hero”, 51:30")

![Liveness ve readiness probe'larının başarısızlık durumundaki davranış farkı](../assets/diagrams/probe-karsilastirma.svg "Özel diyagram")

## Probe manifesti ve parametreleri

Probe'lar pod'a değil, **pod içindeki bir container'a** eklenir. Aşağıda, HTTP istekleri alabilen bir test API'si (`simple-service`) çalıştıran pod'a eklenmiş bir liveness probe var:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: liveness-demo
spec:
  containers:
  - name: simple-service
    image: registry.example.com/simple-service:1.0   # HTTP API sunan bir test uygulaması
    ports:
    - containerPort: 8080
    livenessProbe:            # container seviyesinde
      httpGet:                # probe'un "sopası": belirli port ve yola HTTP GET
        path: /healthz
        port: 8080
      initialDelaySeconds: 2  # container başladıktan ne kadar sonra ilk kontrol
      periodSeconds: 5        # sonrasında ne sıklıkla
      timeoutSeconds: 1       # yanıt için ne kadar beklenecek
      failureThreshold: 3     # kaç ARDIŞIK başarısızlıktan sonra harekete geçilecek
```

| Parametre | Anlamı |
|---|---|
| `httpGet` / `tcpSocket` / `exec` | Probe yöntemi. HTTP isteği alabilen bir uygulamada belirli bir port ve yola GET gönderilir. Her container bu yöntemi desteklemez; başka yöntemler de vardır (TCP bağlantısı açmak, container içinde komut çalıştırmak). |
| `initialDelaySeconds` | Pod oluşturulduktan sonra container'ın "ayağa kalkması" için ilk dürtmeden önce kaç saniye beklenecek. |
| `periodSeconds` | Sonrasında ne sıklıkla probe yapılacak. Örnekte: oluşturma → 2 sn → probe → 5 sn → probe → 5 sn → … sonsuza dek. Çok sık probe yapmak hata bulma olasılığını artırır; gecikme önemlidir. |
| `timeoutSeconds` | "Tık tık, iyi misin?" dedikten sonra container'a yanıt için tanınan süre. Yanıt hiç gelmezse veya geç gelirse bu bir "strike"tır. |
| `failureThreshold` | Kaç **ardışık** başarısızlıktan sonra harekete geçileceği. Liveness'ta bu, container'ı (pod'u değil) öldürmek demektir. |

**Liveness ile readiness probe yazmak arasındaki fark neredeyse sıfırdır**: yukarıdakini aynen bırakıp `livenessProbe` yerine `readinessProbe` yazarsanız davranış değişir: üç ardışık başarısızlıktan sonra o pod'a **trafik kesilir** ve probe yeniden başarılı olana kadar kesik kalır. Probe'lar son derece ayrıntılı kontrol sağlar; oluştururken mutlaka dokümantasyonu okuyun.

## Gerçekçi bir readiness örneği

Anton Putra'nın ekip dizini uygulamasında uygulama `/readyz` yolunu sunar ve **yalnızca MongoDB ona yanıt veriyorsa** "hazırım" der:

```yaml
    readinessProbe:
      httpGet:
        path: /readyz
        port: 8080
      initialDelaySeconds: 2   # ilk kontrol container başladıktan 2 sn sonra
      periodSeconds: 3         # sonra her 3 saniyede bir
      timeoutSeconds: 3        # 3 sn içinde yanıt yoksa başarısız
      failureThreshold: 1      # tek bir başarısızlık pod'u "not Ready" yapar
```

![Readiness probe zamanlaması: ilk kontrol 2. saniyede, sonra her 3 saniyede bir; bir hata veya 3 saniye içinde yanıt gelmemesi başarısızlık sayılır.](../assets/frames/v2-readiness-zamanlama.jpg "Kaynak: Video 2 — Anton Putra, “Kubernetes Explained for Beginners”, 19:55")

Kontrol başarısız olduğu sürece pod **Running ama not Ready** durumundadır; `webapp` Service'i onu **hazır endpoint'lerinin dışında bırakır** ve ona yeni bağlantı göndermez.

![MongoDB henüz açılırken: uygulama container'ı Running ama /readyz 503 döndüğü için "not Ready"; Service ona trafik göndermez.](../assets/frames/v2-readiness-probe.jpg "Kaynak: Video 2 — Anton Putra, “Kubernetes Explained for Beginners”, 15:35")

!!! tip "Neden burada liveness değil readiness?"
    Kubelet bu durumda container'ı **yeniden başlatmaz** ve bu tam olarak istediğimiz şeydir: uygulamayı yeniden başlatmak veritabanını geri getirmez. MongoDB yanıt verdiğinde kontrol geçer, pod **Ready** olur ve Service ona bağlantı göndermeye başlar. Kural: *container'ın kendisi kurtarılamaz biçimde takıldıysa* **liveness**; *geçici olarak trafik alamıyorsa* (bağımlılık hazır değil, ısınıyor) **readiness**.

Bu davranışın canlı denemesini — veritabanını sıfıra ölçekleyip uygulama pod'larının yeniden başlatılmadan "not Ready"ye geçmesini — [Uygulamalı Proje](18-uygulamali-proje.html) bölümünde göreceğiz.
