# Kubernetes Türkçe Rehber

> Dört kapsamlı YouTube eğitim videosunun **tamamından**, tekrarsız bir **küme birleşimi** olarak derlenmiş, görsellerle ve özel diyagramlarla zenginleştirilmiş Türkçe Kubernetes rehberi. Teknik terimler (pod, node, Deployment, Service…) İngilizce bırakılmıştır.

Site tamamen statiktir ve **GitHub Pages** üzerinde doğrudan yayınlanabilir (derleme adımı gerekmez; HTML dosyaları depoda hazırdır).

## İçindekiler

| # | Bölüm | Konu |
|---|---|---|
| 01 | [Kubernetes Nedir ve Neden Var?](content/01-kubernetes-nedir.md) | Container'lar, problemler, desired state ve reconciliation |
| 02 | [Kubernetes Mimarisi](content/02-mimari.md) | Control plane, worker node, kubectl/kubeconfig, bir pod'un doğuşu |
| 03 | [Yerel Kurulum: minikube ve kubectl](content/03-kurulum-minikube-kubectl.md) | Kurulum, cluster başlatma, minikube komutları |
| 04 | [YAML ve Manifest Anatomisi](content/04-yaml-ve-manifest.md) | YAML, manifest iskeleti, spec/status, imperative vs declarative, API deprecation |
| 05 | [Pod ve Temel kubectl Komutları](content/05-pod-ve-kubectl.md) | get/describe/apply/delete/run, port-forward, exec, cp, logs |
| 06 | [Labels ve Selectors](content/06-labels-selectors.md) | Label'lar, `-L`/`-l`, nesneleri birbirine bağlamak |
| 07 | [Deployment ve ReplicaSet](content/07-deployment-replicaset.md) | Ölçekleme, self-healing, rolling update, rollback, Recreate |
| 08 | [Namespace](content/08-namespace.md) | Varsayılan namespace'ler, kullanım senaryoları, kubens |
| 09 | [Kaynak Yönetimi](content/09-kaynak-yonetimi.md) | metrics-server, requests/limits, ResourceQuota |
| 10 | [Probe'lar: Liveness ve Readiness](content/10-probes.md) | Running ≠ Ready, probe parametreleri |
| 11 | [ConfigMap ve Secret](content/11-configmap-secret.md) | env, envFrom, volume mount, subPath, base64 ≠ şifreleme |
| 12 | [Volume ve Kalıcı Depolama](content/12-volume-kalici-depolama.md) | PV, PVC, StorageClass, hostPath demo |
| 13 | [StatefulSet](content/13-statefulset.md) | Sticky identity, ordinal adlar, replika başına depolama |
| 14 | [Service ve Cluster İçi Ağ](content/14-service.md) | ClusterIP, headless, NodePort, LoadBalancer, kube-proxy |
| 15 | [Ingress](content/15-ingress.md) | Ingress controller, path/subdomain yönlendirme, TLS |
| 16 | [NetworkPolicy](content/16-network-policy.md) | Ingress/egress kuralları, default deny |
| 17 | [Helm](content/17-helm.md) | Chart, templating, values, release yönetimi, Tiller |
| 18 | [Uygulamalı Proje: Web Uygulaması + MongoDB](content/18-uygulamali-proje.md) | mongo-express + MongoDB, dayanıklılık testleri |
| 19 | [Özet ve kubectl Cheat Sheet](content/19-ozet-ve-cheatsheet.md) | Tüm komutlar ve altın kurallar |
| Ek | [Kaynak Videolar ve Kapsam Matrisi](content/20-kaynaklar-kapsam-matrisi.md) | Her video bölümünün rehberdeki karşılığı |

## Kaynak videolar

| # | Video | Kanal | Süre |
|---|---|---|---|
| 1 | [Kubernetes Simply Explained](https://www.youtube.com/watch?v=Xv9dnKHO8tg) | TechWorld with Nana | 4:13 |
| 2 | [Kubernetes Explained for Beginners](https://www.youtube.com/watch?v=o2zAj8WRNIY) | Anton Putra | 24:46 |
| 3 | [Kubernetes Zero to Hero: The Complete Beginner's Guide (2025 Edition)](https://www.youtube.com/watch?v=MTHGoGUFpvE) | Alta3 Research | 2:50:07 |
| 4 | [Kubernetes Tutorial for Beginners [FULL COURSE in 4 Hours]](https://www.youtube.com/watch?v=X48VuDVv0do) | TechWorld with Nana | 3:36:55 |

Videolardan alınan ekran görüntüleri eğitim amacıyla, kaynak ve zaman damgası belirtilerek kullanılmıştır; tüm hakları ilgili içerik üreticilerine aittir.

## Site özellikleri

- Daraltılabilir kenar çubuğu (bölümler + alt başlıklar), mobil uyumlu
- İstemci tarafında tam metin arama (`/` veya `Ctrl+K`), Türkçe karakter duyarsız
- Açık/koyu tema (tercih hatırlanır)
- Okuma ilerleme çubuğu, "başa dön" düğmesi, bölüm içi içindekiler
- Kod vurgulama (highlight.js) ve her kod bloğunda **Kopyala** düğmesi
- Mermaid akış şemaları ve özel SVG diyagramlar
- Görseller için lightbox (tıklayınca büyütme)
- Önceki/sonraki bölüm gezintisi

## Dizin yapısı

```text
.
├── index.html                 # Ana sayfa (üretilmiş)
├── chapters/                  # Bölüm sayfaları (üretilmiş HTML)
├── content/                   # Markdown kaynakları (düzenlenecek yer burası)
│   ├── index.md
│   └── 01-…md … 20-…md
├── assets/
│   ├── frames/                # Videolardan alınan doğrulanmış kareler (v<no>-<konu>.jpg)
│   ├── diagrams/              # Özel SVG diyagramlar
│   ├── css/style.css          # Tema (açık/koyu)
│   ├── js/app.js              # Arama, tema, kenar çubuğu, kopyala, lightbox, Mermaid
│   ├── js/search-index.js     # Arama indeksi (üretilmiş)
│   └── logo.svg
├── tools/
│   ├── build.py               # Markdown → HTML + arama indeksi
│   └── diagrams.py            # SVG diyagramlarını yeniden üretir
├── .nojekyll                  # GitHub Pages'in Jekyll işlemesini kapatır
└── README.md
```

## Yerelde önizleme

```bash
python3 -m http.server 8000
# Tarayıcıda: http://localhost:8000
```

(Dosyaları doğrudan `file://` ile açmak da çalışır; highlight.js ve Mermaid CDN'den yüklenir, internet bağlantısı gerekir.)

## İçeriği düzenleyip yeniden derlemek

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install markdown pygments
python3 tools/build.py        # content/*.md → index.html + chapters/*.html + assets/js/search-index.js
python3 tools/diagrams.py     # (isteğe bağlı) assets/diagrams/*.svg ve assets/logo.svg'yi yeniden üretir
```

Markdown kuralları:

- Tek başına bir paragraftaki görsel otomatik olarak `<figure>` olur: `![Altyazı](../assets/frames/x.jpg "Kaynak: …")` (alt metin altyazı, başlık kaynak satırı olur).
- ```` ```mermaid ```` blokları diyagram olarak çizilir.
- `<!--TOC-->` işareti bölüm içi içindekiler tablosuyla değiştirilir.
- `!!! note|tip|warning|danger|info "Başlık"` ile uyarı kutuları.

## GitHub Pages'te yayınlamak

1. GitHub'da yeni bir depo oluşturun (ör. `kubernetes-turkce-rehber`) ve bu klasörü push edin:
   ```bash
   git remote add origin https://github.com/<kullanıcı>/kubernetes-turkce-rehber.git
   git push -u origin main
   ```
2. Depoda **Settings → Pages → Build and deployment → Source: Deploy from a branch**, **Branch: `main` / `(root)`** seçip kaydedin.
3. Birkaç dakika sonra site `https://<kullanıcı>.github.io/kubernetes-turkce-rehber/` adresinde yayında olur.

Tüm bağlantılar göreli olduğu için alt dizinde (proje sayfası) sorunsuz çalışır.
