# Labels ve Selectors

Label'lar, Kubernetes nesnelerinin tanımlanmasının ve bir araya toplanmasının **birincil yoludur**. Deployment'ların pod'larını, Service'lerin trafiği göndereceği pod'ları, NetworkPolicy'lerin kuralları uygulayacağı pod'ları bulması hep label'lar sayesindedir. Bu yüzden onları ayrı bir bölümde, Deployment ve Service'ten **önce** öğreniyoruz.

<!--TOC-->

## Label nedir? Kulak küpesi benzetmesi

"Label" aslında biraz talihsiz bir isimdir; **tag (etiket)** demek daha doğru olurdu. Bir çiftlikteki inekleri düşünün: her biri sürünün bir üyesidir; evcil hayvan gibi tek tek isim verilmez. Irkını, mizacını, çiftliğini, yaşını takip edebilmek için kulaklarına **küpe** takılır. Bu küpeler bir tür metadata'dır ve bir hayvanı diğerinden ayırt etmeye, onları gruplamaya yarar.

Kubernetes'te de durum budur ("pets vs. cattle"): pod'lar evcil hayvan değil sürü üyesidir. Label'lar:

- Basitçe **key-value çiftleridir** (`app: nginx`, `tier: backend`, `env: prod`).
- Pod'lardan node'lara kadar **her tür nesneye** konabilir (namespace'lere bile).
- Amacı, birden çok nesneyi **gruplamak, görüntülemek ve hepsinin üzerinde aynı anda işlem yapmaktır**.
- Neredeyse istediğiniz her şey olabilir; en iyi label'lar **açıklayıcı ve benzersiz** olanlardır.

!!! warning
    Yanlış nesneye yanlış label koymak istenmeyen sonuçlar doğurabilir: örneğin bir pod yanlışlıkla bir Service'in selector'üne uyarsa trafik almaya başlar.

## Label'ları tanımlamak

Manifestte label'lar `metadata.labels` altına yazılır:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: demo-pod
  labels:
    app: nginx
    environment: dev
    tier: frontend
    owner: team-a
spec:
  containers:
  - name: nginx
    image: nginx
```

Label eklemek veya değiştirmek için manifesti düzenleyip `kubectl apply` yapmak tamamen geçerlidir: Kubernetes çalışan pod'ların label'larını değiştirmekten memnuniyet duyar.

## Komut satırından label yönetimi

```bash
kubectl get pods --show-labels            # LABELS sütununu ekler
kubectl label pod demo-pod awesome=sauce  # label ekle (komut satırında ":" değil "=" kullanılır!)
kubectl label pod demo-pod awesome=training
# error: 'awesome' already has a value (sauce), and --overwrite is false
kubectl label pod demo-pod awesome=training --overwrite   # mevcut değeri değiştir
kubectl label pod demo-pod awesome-                       # key'in sonuna "-" koyarak label'ı kaldır
```

Bir nesneye koyabileceğiniz label sayısının pratikte bir sınırı yoktur; ama aynı key'e ikinci bir değer veremezsiniz, değiştirmek için `--overwrite` gerekir.

### Label'a göre sütun: -L

`-L <key>` (büyük L) çıktıya o key için bir sütun ekler. Hangi pod'larda bir label'ın olup olmadığını karşılaştırmak için çok temiz bir görünüm sağlar:

```bash
kubectl label pod demo-pod alta3=awesome
kubectl run another-pod --image=nginx
kubectl get pods -L alta3
# NAME          READY   STATUS    RESTARTS   AGE   ALTA3
# another-pod   1/1     Running   0          5s
# demo-pod      1/1     Running   0          3m    awesome
```

### Selector ile filtrelemek: -l

Üretim boyutundaki bir cluster'da yüzlerce pod olur. Samanlıktaki iğneleri bulmak için **label selector** kullanılır (`-l`, küçük L):

```bash
kubectl get pods -l alta3=awesome         # yalnızca bu label'ı taşıyan pod'lar
kubectl get pods -l 'app=nginx,tier=frontend'   # birden çok koşul (VE)
kubectl delete pods -l app=test           # eşleşen tüm pod'ları sil
```

Birbirine hiç bağlı olmayan üç pod, aynı label'ı taşıdıkları için tek komutla seçilebilir.

## Selector'ler nesneleri nasıl birbirine bağlar?

Deployment'lar, Service'ler ve NetworkPolicy'ler hangi pod'larla ilgilendiklerini **label selector** ile bulur. Anton Putra'nın örneğinde tek bir label — `app: webapp` — üç yeri birbirine bağlar:

1. **Pod template'i** (Deployment içindeki pod tarifi) label'ı **koyar**.
2. **Deployment'ın selector'ü** bu label'la hangi pod'ların kendisine ait olduğunu sayar.
3. **Service'in selector'ü** aynı label'la trafiği göndereceği pod'ları bulur.

![Tek bir label (app: webapp) üç yeri birbirine bağlar: pod template, Deployment selector'ü ve Service selector'ü. Service'i pod'lara bağlayan ad değil label'dır.](../assets/frames/v2-label-selector.jpg "Kaynak: Video 2 — Anton Putra, “Kubernetes Explained for Beginners”, 17:55")

```mermaid
flowchart LR
  subgraph DEP["Deployment: webapp"]
    SEL1["selector.matchLabels<br/>app: webapp"]
    TPL["template.metadata.labels<br/>app: webapp"]
  end
  TPL -- "pod'lara label koyar" --> P1["Pod webapp-7d…-abc<br/>app: webapp"]
  TPL --> P2["Pod webapp-7d…-xyz<br/>app: webapp"]
  SEL1 -. "sayar / sahiplenir" .-> P1 & P2
  SVC["Service: webapp<br/>selector: app: webapp"] -. "trafik gönderir" .-> P1 & P2
  P3["Pod other<br/>app: other"]
  SVC -. "eşleşmez ✗" .-x P3
```

Kritik ayrıntılar:

- **Selector yalnızca eşleştirir; hiçbir şeye label koymaz.** Label'ı pod template'i koyar.
- İkisi de `webapp` adını taşısa da Service'i pod'lara bağlayan **ad değil label'dır**.
- Selector'ü template label'ıyla eşleşmeyen bir Deployment, **API server tarafından reddedilir**.
- Selector'ünde yazım hatası olan bir Service ise **yine de oluşturulur**, ama trafik gönderecek hiçbir pod'u olmaz ve sizi uyaracak **hiçbir hata mesajı da çıkmaz**. (`kubectl describe service <ad>` ile `Endpoints` alanının boş olduğunu görerek fark edersiniz.)
- Service selector'ünde birden çok label varsa pod'un **hepsini** taşıması gerekir; yalnızca biri yetmez.

Label'lara sadece pod'larda değil; NetworkPolicy'deki `namespaceSelector` örneğinde olduğu gibi namespace'lerde de ihtiyaç duyacağız ([Bölüm 16](16-network-policy.html)).
