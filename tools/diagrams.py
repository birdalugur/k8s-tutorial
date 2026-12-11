#!/usr/bin/env python3
"""assets/diagrams/*.svg ve assets/logo.svg dosyalarını üretir.
Kullanım: python3 tools/diagrams.py"""
import os
from xml.sax.saxutils import escape as esc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "diagrams")
os.makedirs(OUT, exist_ok=True)

C = dict(
    blue="#326ce5", blueL="#e8f0fe", green="#2e7d32", greenL="#e8f5e9",
    orange="#ef6c00", orangeL="#fff3e0", purple="#6a1b9a", purpleL="#f3e5f5",
    red="#c62828", redL="#ffebee", gray="#546e7a", grayL="#eceff1",
    teal="#00838f", tealL="#e0f7fa", yellowL="#fffde7", yellow="#f9a825",
    ink="#1f2937", muted="#6b7280",
)
FONT = "Inter, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', Menlo, Consolas, monospace"


class SVG:
    def __init__(self, w, h, title):
        self.w, self.h, self.parts = w, h, []
        self.title = title

    def add(self, s):
        self.parts.append(s)

    def rect(self, x, y, w, h, fill="#fff", stroke=C["gray"], rx=10, sw=1.5, dash=None, op=1):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="{sw}"{d} opacity="{op}"/>')

    def text(self, x, y, s, size=14, color=None, weight="normal", anchor="middle", mono=False, italic=False):
        color = color or C["ink"]
        fam = MONO if mono else FONT
        st = ' font-style="italic"' if italic else ""
        self.add(f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" fill="{color}" '
                 f'font-weight="{weight}" text-anchor="{anchor}"{st}>{esc(s)}</text>')

    def box(self, x, y, w, h, title, lines=(), fill=None, stroke=None, tsize=15, lsize=12.5,
            mono_lines=False, rx=10, dash=None, title_color=None):
        fill = fill or C["blueL"]
        stroke = stroke or C["blue"]
        self.rect(x, y, w, h, fill, stroke, rx=rx, dash=dash)
        n = len(lines)
        total = tsize + n * (lsize + 5)
        ty = y + h / 2 - total / 2 + tsize * 0.85
        self.text(x + w / 2, ty, title, tsize, title_color or C["ink"], "600")
        for i, l in enumerate(lines):
            self.text(x + w / 2, ty + (i + 1) * (lsize + 5) + 2, l, lsize, C["muted"], mono=mono_lines)

    def group(self, x, y, w, h, label, stroke=None, fill=None, dash="6 4", lsize=13, anchor="start"):
        stroke = stroke or C["gray"]
        fill = fill or "none"
        self.rect(x, y, w, h, fill, stroke, rx=14, dash=dash)
        tx = x + 14 if anchor == "start" else x + w / 2
        self.text(tx, y + 20, label, lsize, stroke, "700", anchor=anchor)

    def arrow(self, x1, y1, x2, y2, label=None, color=None, dash=None, lpos=0.5, loff=-7, lsize=12, both=False, lanchor="middle"):
        color = color or C["gray"]
        mid = {C["gray"]: "g", C["blue"]: "b", C["green"]: "gr", C["red"]: "r", C["orange"]: "o", C["purple"]: "p", C["teal"]: "t"}.get(color, "g")
        d = f' stroke-dasharray="{dash}"' if dash else ""
        ms = f' marker-start="url(#s{mid})"' if both else ""
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="2"{d} '
                 f'marker-end="url(#a{mid})"{ms}/>')
        if label:
            lx = x1 + (x2 - x1) * lpos
            ly = y1 + (y2 - y1) * lpos + loff
            self.text(lx, ly, label, lsize, color, "600", anchor=lanchor)

    def path(self, d, color=None, dash=None, label=None, lx=0, ly=0, lsize=12):
        color = color or C["gray"]
        mid = {C["gray"]: "g", C["blue"]: "b", C["green"]: "gr", C["red"]: "r", C["orange"]: "o", C["purple"]: "p", C["teal"]: "t"}.get(color, "g")
        ds = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2"{ds} marker-end="url(#a{mid})"/>')
        if label:
            self.text(lx, ly, label, lsize, color, "600")

    def render(self):
        markers = []
        for k, col in [("g", C["gray"]), ("b", C["blue"]), ("gr", C["green"]), ("r", C["red"]),
                       ("o", C["orange"]), ("p", C["purple"]), ("t", C["teal"])]:
            markers.append(f'<marker id="a{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
                           f'markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{col}"/></marker>')
            markers.append(f'<marker id="s{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
                           f'markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{col}"/></marker>')
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" '
                f'height="{self.h}" role="img" aria-label="{esc(self.title)}">\n<title>{esc(self.title)}</title>\n'
                f'<defs>{"".join(markers)}</defs>\n'
                f'<rect x="0" y="0" width="{self.w}" height="{self.h}" rx="16" fill="#ffffff"/>\n')
        return head + "\n".join(self.parts) + "\n</svg>\n"

    def save(self, name):
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(self.render())


def header(s, title, sub=None):
    s.text(s.w / 2, 38, title, 22, C["ink"], "700")
    if sub:
        s.text(s.w / 2, 62, sub, 13.5, C["muted"])


# 1) Cluster mimarisi -------------------------------------------------------
def cluster():
    s = SVG(1100, 640, "Kubernetes cluster mimarisi")
    header(s, "Kubernetes Cluster Mimarisi", "Control plane kararları verir; worker node'lar pod'ları çalıştırır")
    s.box(30, 270, 130, 80, "kubectl", ["kubeconfig ile"], C["grayL"], C["gray"])
    s.group(190, 90, 330, 520, "CONTROL PLANE", C["blue"], "#f7faff")
    s.box(215, 130, 280, 90, "API server", ["tek giriş kapısı", "kimlik doğrulama + doğrulama"])
    s.box(215, 250, 280, 80, "etcd", ["cluster'ın key-value beyni", "desired state + status"], C["purpleL"], C["purple"])
    s.box(215, 360, 280, 80, "Scheduler", ["pod'u hangi node'a koymalı?"])
    s.box(215, 470, 280, 100, "Controller manager", ["Deployment / ReplicaSet / Node…", "controller'ları: desired vs actual", "farkı kapatır (reconciliation)"])
    s.arrow(160, 300, 213, 180, "REST / HTTPS", C["gray"], lpos=0.45, loff=-6)
    s.arrow(355, 222, 355, 248, both=True)
    s.path("M 215 400 L 202 400 L 202 190 L 213 190", C["blue"], dash="4 3")
    s.path("M 495 520 L 508 520 L 508 190 L 497 190", C["blue"], dash="4 3")
    for i, (x, name) in enumerate([(580, "Worker node 1"), (840, "Worker node 2")]):
        s.group(x, 90, 240, 520, name.upper(), C["green"], "#f8fcf8")
        s.box(x + 20, 130, 200, 70, "kubelet", ["pod'ları başlatır, durum bildirir"], C["greenL"], C["green"])
        s.box(x + 20, 220, 200, 70, "kube-proxy", ["Service → pod yönlendirme"], C["greenL"], C["green"])
        s.box(x + 20, 310, 200, 70, "Container runtime", ["containerd, CRI-O…"], C["greenL"], C["green"])
        for j in range(2 if i == 0 else 3):
            yy = 400 + j * 66
            s.rect(x + 30, yy, 180, 56, C["orangeL"], C["orange"], rx=10)
            s.text(x + 120, yy + 22, f"Pod (IP 10.244.{i}.{j+5})", 12.5, C["ink"], "600")
            s.rect(x + 50, yy + 30, 140, 20, "#fff", C["orange"], rx=5, sw=1)
            s.text(x + 120, yy + 44, "container", 11, C["muted"])
    s.arrow(497, 165, 598, 165, "izler / talimat", C["blue"], lpos=0.5)
    s.path("M 497 150 C 560 110, 780 110, 858 128", C["blue"])
    s.text(550, 628, "Cluster network (CNI) farklı node'lardaki pod'ları birbirine bağlar • Cluster DNS adları IP'lere çevirir", 12.5, C["muted"])
    s.save("cluster-mimarisi.svg")


# 2) Deployment hiyerarşisi ------------------------------------------------
def deployment():
    s = SVG(1100, 560, "Deployment, ReplicaSet, Pod ve Container hiyerarşisi")
    header(s, "Deployment → ReplicaSet → Pod → Container", "Her katman bir alttakini yönetir; siz yalnızca en üsttekiyle konuşursunuz")
    s.group(30, 85, 640, 445, "Deployment: web (replicas: 3, strategy: RollingUpdate)", C["blue"], "#f7faff", dash=None)
    s.group(55, 125, 590, 385, "ReplicaSet: web-7d9f8c6b5 (pod-template-hash)", C["purple"], "#fbf7fd", dash=None)
    for i, h in enumerate(["x2k9p", "m4q7z", "t8r1c"]):
        x = 80 + i * 188
        s.rect(x, 165, 170, 320, C["orangeL"], C["orange"], rx=12)
        s.text(x + 85, 192, "Pod", 15, C["ink"], "700")
        s.text(x + 85, 212, f"web-7d9f8c6b5-{h}", 11, C["muted"], mono=True)
        s.text(x + 85, 232, "label: app=web", 11.5, C["orange"], "600")
        s.rect(x + 15, 250, 140, 100, "#fff", C["orange"], rx=8, sw=1.2)
        s.text(x + 85, 280, "container", 13, C["ink"], "600")
        s.text(x + 85, 300, "nginx:1.25", 11.5, C["muted"], mono=True)
        s.text(x + 85, 320, "port 80", 11.5, C["muted"])
        s.text(x + 85, 380, f"IP 10.244.{i}.7", 11.5, C["muted"])
        s.text(x + 85, 405, "geçici (ephemeral)", 11.5, C["muted"], italic=True)
    # sağ panel: rolling update
    s.group(700, 85, 370, 445, "Rolling update (image: 1.25 → 1.26)", C["teal"], "#f5fdfe", dash=None)
    s.box(725, 125, 150, 70, "RS v1 (eski)", ["replicas 3 → 2 → … → 0"], C["purpleL"], C["purple"], lsize=11.5, tsize=14)
    s.box(895, 125, 150, 70, "RS v2 (yeni)", ["replicas 0 → 1 → … → 3"], C["tealL"], C["teal"], lsize=11.5, tsize=14)
    steps = [("1", "Yeni RS bir pod oluşturur"), ("2", "Yeni pod Ready olunca"), ("3", "eski RS bir pod siler"),
             ("4", "Tekrar… kesintisiz güncelleme"), ("5", "Eski RS 0 replika ile saklanır"), ("↩", "rollout undo → eski RS büyür")]
    for i, (n, t) in enumerate(steps):
        yy = 225 + i * 46
        s.add(f'<circle cx="745" cy="{yy}" r="14" fill="{C["teal"]}"/>')
        s.text(745, yy + 5, n, 13, "#fff", "700")
        s.text(772, yy + 5, t, 13.5, C["ink"], anchor="start")
    s.text(885, 515, "Recreate: önce hepsi silinir, sonra yeniler (kesinti)", 12, C["red"], "600")
    s.save("deployment-hiyerarsi.svg")


# 3) Namespace ------------------------------------------------------------
def namespace():
    s = SVG(1100, 580, "Namespace yapısı")
    header(s, "Namespace: Cluster İçinde Sanal Cluster'lar", "Adlar namespace içinde benzersizdir; namespace'ler bir güvenlik sınırı değildir")
    s.group(30, 85, 800, 470, "KUBERNETES CLUSTER", C["blue"], "#fbfcff")
    nss = [("default", "başlangıçta her şey buraya", C["blue"], C["blueL"]),
           ("kube-system", "sistem süreçleri — dokunmayın", C["red"], C["redL"]),
           ("kube-public", "herkese açık cluster bilgisi", C["gray"], C["grayL"]),
           ("kube-node-lease", "node heartbeat'leri", C["gray"], C["grayL"])]
    for i, (n, d, st, f) in enumerate(nss):
        x = 50 + i * 193
        s.box(x, 120, 180, 80, n, [d], f, st, tsize=14, lsize=11)
    # custom namespaces
    s.group(50, 225, 365, 310, "namespace: app", C["green"], "#f6fbf6", dash=None)
    s.box(70, 260, 150, 60, "Deployment", ["webapp"], C["greenL"], C["green"], tsize=13.5, lsize=11.5)
    s.box(245, 250, 150, 80, "ConfigMap", ["db_url:", "mongodb-service", ".database"], C["yellowL"], C["yellow"], tsize=13.5, lsize=11, mono_lines=True)
    s.box(70, 350, 150, 60, "Secret", ["db-secret"], C["greenL"], C["green"], tsize=13.5, lsize=11.5)
    s.box(245, 350, 150, 60, "Service", ["webapp"], C["greenL"], C["green"], tsize=13.5, lsize=11.5)
    s.text(232, 450, "ConfigMap/Secret başka namespace'ten", 12, C["muted"])
    s.text(232, 468, "kullanılamaz → her namespace'te kendi kopyası", 12, C["muted"])
    s.group(445, 225, 365, 310, "namespace: database", C["purple"], "#fbf7fd", dash=None)
    s.box(465, 260, 150, 60, "Service", ["mongodb-service"], C["purpleL"], C["purple"], tsize=13.5, lsize=11.5)
    s.box(640, 260, 150, 60, "Deployment", ["mongodb"], C["purpleL"], C["purple"], tsize=13.5, lsize=11.5)
    s.arrow(617, 290, 638, 290, color=C["purple"])
    s.arrow(397, 290, 463, 290, color=C["purple"])
    s.box(465, 345, 325, 70, "DNS adı: service-adı.namespace", ["mongodb-service.database", "(.svc.cluster.local)"], C["yellowL"], C["yellow"], tsize=13, lsize=12, mono_lines=True)
    s.text(627, 460, "Service'lere namespace'ler arasında", 12, C["muted"])
    s.text(627, 478, "DNS ile erişilebilir", 12, C["muted"])
    # cluster-scoped
    s.group(855, 85, 215, 470, "NAMESPACE'E AİT DEĞİL", C["orange"], "#fffaf3")
    for i, n in enumerate(["Node", "PersistentVolume", "StorageClass", "Namespace", "ClusterRole"]):
        s.box(875, 125 + i * 72, 175, 54, n, [], C["orangeL"], C["orange"], tsize=13.5)
    s.text(962, 520, "kubectl api-resources", 11.5, C["muted"], mono=True)
    s.text(962, 538, "--namespaced=false", 11.5, C["muted"], mono=True)
    s.save("namespace.svg")


# 4) Probe karşılaştırma --------------------------------------------------
def probes():
    s = SVG(1100, 520, "Liveness ve readiness probe karşılaştırması")
    header(s, "Liveness vs Readiness Probe", "İkisini de kubelet çalıştırır; başarısızlığın sonucu farklıdır")
    for k, (x, title, col, colL) in enumerate([(30, "livenessProbe — 'Container canlı mı?'", C["red"], C["redL"]),
                                               (565, "readinessProbe — 'Trafik almaya hazır mı?'", C["green"], C["greenL"])]):
        s.group(x, 85, 505, 410, title, col, "#fff", dash=None, lsize=14.5)
        s.box(x + 25, 125, 150, 70, "kubelet", ["periodSeconds aralığıyla"], C["grayL"], C["gray"], lsize=11.5)
        s.box(x + 330, 125, 150, 70, "Container", ["GET /healthz :8080", "veya tcp / exec"], colL, col, lsize=11.5)
        s.arrow(x + 177, 160, x + 328, 160, "probe", col)
        s.box(x + 25, 230, 210, 60, "Başarılı ✓", ["hiçbir şey yapılmaz"], C["greenL"], C["green"], lsize=11.5)
        s.box(x + 270, 230, 210, 60, f"failureThreshold kez ✗", ["başarısız"], C["redL"], C["red"], lsize=11.5)
        if k == 0:
            s.box(x + 25, 320, 455, 80, "kubelet container'ı YENİDEN BAŞLATIR", ["RESTARTS sayısı artar • takılı kalmış (deadlock) uygulamaları kurtarır"], C["redL"], C["red"], tsize=14.5, lsize=12)
            s.text(x + 252, 440, "Dikkat: bağımlılık (DB) çöktüğünde liveness'ı", 12.5, C["muted"])
            s.text(x + 252, 460, "başarısız yapmayın → gereksiz restart döngüsü", 12.5, C["muted"])
        else:
            s.box(x + 25, 320, 455, 80, "Pod Running ama NOT READY", ["Service endpoint listesinden çıkarılır • yeniden başlatma YOK", "Probe geçince endpoint'e geri döner"], C["orangeL"], C["orange"], tsize=14.5, lsize=12)
            s.text(x + 252, 440, "Örnek: /readyz yalnızca MongoDB yanıt verirse 200 döner", 12.5, C["muted"])
            s.text(x + 252, 460, "initialDelaySeconds • periodSeconds • timeoutSeconds", 12.5, C["muted"])
        s.arrow(x + 375, 292, x + 375, 318, color=C["red"])
    s.save("probe-karsilastirma.svg")


# 5) ConfigMap / Secret bağlama -------------------------------------------
def cmsecret():
    s = SVG(1100, 560, "ConfigMap ve Secret'ın pod'a bağlanma yolları")
    header(s, "ConfigMap ve Secret'ı Pod'a Bağlamak", "Aynı üç yol ikisi için de geçerlidir; Secret değerleri base64'tür (şifreli değil!)")
    s.box(30, 110, 260, 150, "ConfigMap: app-config", ["database_url: mongodb-service", "MONGO_DB: team_directory", "heroes.txt: |", "  Superman …"], C["blueL"], C["blue"], lsize=12, mono_lines=True)
    s.box(30, 320, 260, 150, "Secret: db-secret", ["type: Opaque", "password: cGFzc3dvcmQ=", "(echo -n 'password' | base64)", "RBAC + etcd encryption"], C["redL"], C["red"], lsize=12, mono_lines=True)
    s.group(560, 90, 510, 440, "POD", C["orange"], "#fffaf3", dash=None)
    s.box(590, 130, 450, 110, "1) env + valueFrom", ["configMapKeyRef / secretKeyRef", "tek key → tek ortam değişkeni"], C["yellowL"], C["yellow"], lsize=12)
    s.box(590, 255, 450, 90, "2) envFrom", ["configMapRef / secretRef: tüm key'ler → ortam değişkenleri"], C["yellowL"], C["yellow"], lsize=12)
    s.box(590, 360, 450, 140, "3) volumes + volumeMounts", ["key'ler dosya olur: mountPath /heroes/heroes.txt", "⚠ mountPath mevcut dizinin üzerine yazar", "→ tek dosya için subPath: heroes.txt"], C["yellowL"], C["yellow"], lsize=12)
    for y in (185, 300, 430):
        s.arrow(292, 185 if y != 430 else 230, 588, y, color=C["blue"])
        s.arrow(292, 395, 588, y + 8, color=C["red"], dash="5 4")
    s.text(30, 510, "Aynı namespace'te olmalı • Deployment'tan ÖNCE oluşturulmalı", 12.5, C["muted"], anchor="start")
    s.save("configmap-secret-baglama.svg")


# 6) Depolama katmanları --------------------------------------------------
def storage():
    s = SVG(1100, 620, "Kubernetes depolama katmanları")
    header(s, "Kalıcı Depolama Katmanları", "Container → Volume → PVC → PV → StorageClass → gerçek depolama")
    layers = [
        ("Container: mountPath /data/db", "uygulama veriyi bu dizine yazar", C["orangeL"], C["orange"]),
        ("Pod: volumes → persistentVolumeClaim", "claimName: mongo-data", C["orangeL"], C["orange"]),
        ("PersistentVolumeClaim (PVC)", "1Gi • ReadWriteOnce • storageClassName — 'anahtar'", C["greenL"], C["green"]),
        ("PersistentVolume (PV)", "gerçek depolamaya arayüz — 'dolap' • PVC ile 1:1 bağlanır (Bound)", C["purpleL"], C["purple"]),
        ("StorageClass", "provisioner: kubernetes.io/aws-ebs • parameters • dinamik oluşturma", C["blueL"], C["blue"]),
    ]
    for i, (t, d, f, st) in enumerate(layers):
        y = 90 + i * 92
        s.box(200, y, 520, 70, t, [d], f, st, tsize=15, lsize=12)
        if i < len(layers) - 1:
            s.arrow(460, y + 72, 460, y + 90, color=C["gray"])
    for i, n in enumerate(["NFS sunucusu", "Bulut diski (EBS, GCE PD)", "Yerel disk (hostPath)"]):
        s.box(200 + i * 178, 555, 164, 46, n, [], C["grayL"], C["gray"], tsize=12.5)
    s.arrow(460, 552, 460, 532, color=C["gray"])
    # sorumluluk sütunları
    s.rect(30, 90, 150, 254, C["greenL"], C["green"], rx=12, dash="6 4")
    s.text(105, 190, "Geliştirici", 14, C["green"], "700")
    s.text(105, 210, "(Kubernetes user)", 12, C["green"])
    s.text(105, 236, "namespaced", 12, C["muted"], italic=True)
    s.text(105, 256, "talep eder", 12, C["muted"], italic=True)
    s.rect(30, 366, 150, 166, C["purpleL"], C["purple"], rx=12, dash="6 4")
    s.text(105, 430, "Admin", 14, C["purple"], "700")
    s.text(105, 450, "cluster seviyesi", 12, C["muted"], italic=True)
    s.text(105, 470, "namespace'siz", 12, C["muted"], italic=True)
    s.group(745, 90, 325, 440, "HATIRLA", C["red"], "#fffafa")
    notes = ["Pod ölür, PVC + PV + veri kalır", "Yeni pod aynı claim'i mount eder", "Veritabanı için uzak depolama:",
             "  her node'dan erişilebilir olmalı", "PVC yedek DEĞİLDİR", "Kubernetes veriyi yönetmez;",
             "  yedekleme sizin işiniz", "ConfigMap/Secret da birer", "  (yerel) volume türüdür",
             "Bir pod birden çok volume kullanabilir"]
    for i, n in enumerate(notes):
        cont = n.startswith("  ")
        s.text(782 if cont else 765, 135 + i * 37 - (14 if cont else 0), ("" if cont else "• ") + n.strip(), 13, C["ink"], anchor="start")
    s.save("depolama-katmanlari.svg")


# 7) StatefulSet vs Deployment --------------------------------------------
def sts():
    s = SVG(1100, 580, "StatefulSet ve Deployment karşılaştırması")
    header(s, "Deployment vs StatefulSet", "Aynı container spec'i — farklı kimlik, sıra ve depolama davranışı")
    s.group(30, 85, 505, 470, "Deployment (stateless)", C["blue"], "#f7faff", dash=None, lsize=15)
    for i, h in enumerate(["7d9f-x2k9p", "7d9f-m4q7z", "7d9f-t8r1c"]):
        x = 55 + i * 158
        s.box(x, 130, 145, 60, "Pod", [f"web-{h}"], C["orangeL"], C["orange"], lsize=11, mono_lines=True)
    s.text(282, 225, "rastgele hash adlar • rastgele sırayla oluşur/silinir", 12.5, C["muted"])
    s.box(150, 245, 265, 56, "Service (ClusterIP)", ["herhangi bir pod'a load balance"], C["blueL"], C["blue"], lsize=11.5)
    s.box(150, 330, 265, 56, "Ortak PVC (veya hiç)", ["tüm replikalar aynı claim"], C["greenL"], C["green"], lsize=11.5)
    for t in ["✓ Pod'lar özdeş ve birbirinin yerine geçer", "✓ Ölçekleme basit", "✗ Sabit ad / DNS yok", "Kullanım: web uygulamaları, API'ler"]:
        pass
    for i, t in enumerate(["✓ Pod'lar özdeş, birbirinin yerine geçer", "✓ Ölçekleme ve güncelleme basit", "✗ Sabit ad ve DNS kimliği yok", "Örnek: web uygulaması, Node.js API"]):
        s.text(55, 425 + i * 28, t, 13, C["ink"], anchor="start")
    s.group(565, 85, 505, 470, "StatefulSet (stateful)", C["purple"], "#fbf7fd", dash=None, lsize=15)
    for i in range(3):
        x = 590 + i * 158
        s.box(x, 130, 145, 60, f"mysql-{i}", ["master" if i == 0 else "replika (okuma)"], C["orangeL"], C["orange"], lsize=11)
        s.box(x, 245, 145, 56, f"data-mysql-{i}", ["kendi PVC'si"], C["greenL"], C["green"], tsize=12.5, lsize=11)
        s.arrow(x + 72, 192, x + 72, 243, color=C["green"])
        if i < 2:
            s.arrow(x + 147, 150, x + 156, 150, color=C["purple"])
    s.text(817, 326, "0 → 1 → 2 sırayla oluşur • 2 → 1 → 0 sırayla silinir", 12.5, C["purple"], "600")
    s.box(640, 340, 355, 56, "Headless Service (clusterIP: None)", ["mysql-0.mysql • mysql-1.mysql — bireysel DNS"], C["blueL"], C["blue"], lsize=11.5, tsize=13.5)
    for i, t in enumerate(["✓ Sticky identity: ad + DNS yeniden başlatmada korunur", "✓ Aynı kimliğe aynı PV yeniden bağlanır", "✗ Veriyi REPLİKE ETMEZ — DB kendisi yapmalı", "Örnek: MySQL, MongoDB, Elasticsearch"]):
        s.text(590, 425 + i * 28, t, 13, C["ink"], anchor="start")
    s.save("statefulset-vs-deployment.svg")


# 8) Service tipleri -------------------------------------------------------
def svc():
    s = SVG(1100, 640, "Kubernetes Service türleri")
    header(s, "Service Türleri", "Her tür bir öncekinin üzerine inşa edilir: LoadBalancer ⊃ NodePort ⊃ ClusterIP")
    s.box(40, 95, 150, 60, "Dış istemci", ["tarayıcı / curl"], C["grayL"], C["gray"], lsize=11.5)
    s.box(250, 95, 300, 60, "Cloud Load Balancer", ["EXTERNAL-IP 203.0.113.10:80"], C["tealL"], C["teal"], lsize=11.5)
    s.arrow(192, 125, 248, 125, color=C["teal"])
    s.group(30, 180, 760, 430, "Kubernetes cluster", C["blue"], "#fbfcff")
    for i, x in enumerate([60, 430]):
        s.group(x, 215, 330, 370, f"Node {i+1}  (IP 192.168.0.1{i})", C["green"], "#f8fcf8", dash=None, lsize=12.5)
        s.box(x + 20, 250, 290, 50, f"nodePort :30008", ["her node'da açık (30000-32767)"], C["orangeL"], C["orange"], tsize=13.5, lsize=11)
        s.box(x + 20, 320, 290, 50, "kube-proxy (iptables)", ["tüm node'larda aynı tablo"], C["greenL"], C["green"], tsize=13.5, lsize=11)
        s.box(x + 40, 470, 120, 90, "Pod", ["app=web", f"10.244.{i}.5", ":3000"], C["orangeL"], C["orange"], tsize=13, lsize=11)
        s.box(x + 175, 470, 120, 90, "Pod", ["app=web", f"10.244.{i}.6", ":3000"], C["orangeL"], C["orange"], tsize=13, lsize=11)
        s.arrow(x + 165, 302, x + 165, 318, color=C["green"])
    s.arrow(400, 157, 225, 248, "LB → nodePort", C["teal"], lpos=0.55, loff=-4)
    s.arrow(400, 157, 595, 248, color=C["teal"])
    s.box(250, 395, 360, 55, "ClusterIP Service: web  10.96.12.34:3200", ["selector app=web → endpoints (yalnızca Ready pod'lar)"], C["blueL"], C["blue"], tsize=13.5, lsize=11)
    s.arrow(225, 372, 300, 393, color=C["green"])
    s.arrow(595, 372, 560, 393, color=C["green"])
    for x in (160, 290, 530, 660):
        s.arrow(430, 452, x, 468, color=C["blue"])
    s.text(430, 600, "port 3200 (Service, keyfi) → targetPort 3000 (container, eşleşmeli)", 12, C["blue"], "600")
    s.group(815, 95, 255, 515, "Özet", C["gray"], "#fff", dash=None)
    rows = [("ClusterIP", "varsayılan • yalnızca cluster içi", C["blue"]),
            ("Headless", "clusterIP: None • DNS → pod IP'leri", C["purple"]),
            ("NodePort", "<node-IP>:30000-32767 • test", C["orange"]),
            ("LoadBalancer", "bulut LB dış IP • ücretli", C["teal"]),
            ("Ingress", "(Service değil) alan adı/path, HTTPS", C["green"])]
    for i, (n, d, col) in enumerate(rows):
        y = 135 + i * 92
        s.rect(830, y, 225, 78, "#fff", col, rx=10)
        s.text(942, y + 28, n, 15, col, "700")
        words = d.split(" • ")
        for j, w in enumerate(words):
            s.text(942, y + 47 + j * 15, w, 11, C["muted"])
    s.save("service-tipleri.svg")


# 9) Ingress akışı ---------------------------------------------------------
def ingress():
    s = SVG(1100, 560, "Ingress isteğinin yolculuğu")
    header(s, "Ingress: Bir HTTPS İsteğinin Yolculuğu", "Ingress nesnesi kuralları tanımlar; Ingress controller onları uygular")
    s.box(30, 100, 170, 70, "Tarayıcı", ["https://myapp.com/shopping"], C["grayL"], C["gray"], lsize=11)
    s.box(30, 230, 170, 70, "DNS / /etc/hosts", ["myapp.com → giriş IP"], C["grayL"], C["gray"], lsize=11)
    s.arrow(115, 172, 115, 228, "çözümle", C["gray"], lanchor="start", loff=0)
    s.box(250, 100, 190, 70, "Giriş noktası", ["Cloud LB veya harici proxy"], C["tealL"], C["teal"], lsize=11)
    s.arrow(202, 135, 248, 135, color=C["teal"])
    s.group(470, 80, 600, 455, "KUBERNETES CLUSTER", C["blue"], "#fbfcff")
    s.box(495, 105, 250, 80, "Ingress Controller pod", ["örn. NGINX Ingress Controller", "tüm kuralları değerlendirir"], C["greenL"], C["green"], lsize=11)
    s.arrow(442, 135, 493, 140, color=C["teal"])
    s.box(780, 105, 265, 80, "Ingress: myapp-ingress", ["tls: secretName myapp-secret-tls", "rules: host myapp.com"], C["yellowL"], C["yellow"], lsize=11, mono_lines=True)
    s.arrow(778, 145, 747, 145, color=C["yellow"].replace("f9a825", "f9a825"))
    s.box(780, 200, 265, 52, "Secret (kubernetes.io/tls)", ["tls.crt • tls.key — aynı namespace"], C["redL"], C["red"], lsize=11, tsize=13)
    routes = [("/analytics", "analytics-service", 495), ("/shopping", "shopping-service", 680), ("(eşleşme yok)", "default-http-backend", 865)]
    for p, sv, x in routes:
        s.arrow(620, 187, x + 87, 328, p, C["green"], lpos=0.72, loff=-4, lsize=11.5, lanchor="end" if x < 600 else "start")
        s.box(x, 330, 175, 60, sv, ["ClusterIP :80"], C["blueL"], C["blue"], tsize=12.5, lsize=11)
        s.arrow(x + 87, 392, x + 87, 418, color=C["blue"])
        s.box(x + 15, 420, 145, 50, "Pod'lar" if "default" not in sv else "özel 404 sayfası", [], C["orangeL"], C["orange"], tsize=12.5)
    s.text(770, 500, "http: Ingress → Service iletiminde kullanılan protokol • TLS controller'da sonlanır", 12, C["muted"])
    s.text(770, 520, "Alt alan adları: birden çok host (analytics.myapp.com, shopping.myapp.com)", 12, C["muted"])
    s.save("ingress-akisi.svg")


# 10) Helm chart -----------------------------------------------------------
def helm():
    s = SVG(1100, 560, "Helm chart yapısı ve değer birleştirme")
    header(s, "Helm: Chart + Values → Manifest → Release", "Paket yöneticisi + templating engine + release yönetimi")
    s.group(30, 90, 300, 300, "mychart/", C["blue"], "#f7faff", dash=None, lsize=15)
    items = [("Chart.yaml", "ad, sürüm, bağımlılıklar"), ("values.yaml", "varsayılan değerler"),
             ("charts/", "bağımlı chart'lar"), ("templates/", "{{ .Values.x }} içeren YAML'lar"), ("README / LICENSE", "isteğe bağlı")]
    for i, (n, d) in enumerate(items):
        y = 120 + i * 52
        s.rect(50, y, 260, 42, "#fff", C["blue"], rx=8, sw=1.2)
        s.text(62, y + 18, n, 13, C["ink"], "600", anchor="start", mono=True)
        s.text(62, y + 34, d, 11, C["muted"], anchor="start")
    s.box(380, 90, 190, 64, "values.yaml", ["version: 1.0.0, port: 8080"], C["blueL"], C["blue"], lsize=11)
    s.box(380, 170, 190, 64, "-f my-values.yaml", ["version: 2.0.0"], C["orangeL"], C["orange"], lsize=11)
    s.box(380, 250, 190, 64, "--set key=value", ["komut satırı"], C["orangeL"], C["orange"], lsize=11)
    s.box(620, 160, 170, 84, ".Values", ["birleştirilmiş nesne", "(merge)"], C["purpleL"], C["purple"], lsize=11)
    for y in (122, 202, 282):
        s.arrow(572, y, 618, 202, color=C["purple"])
    s.box(620, 290, 170, 70, "templates/", ["şablonlar"], C["blueL"], C["blue"], lsize=11)
    s.box(840, 200, 230, 84, "Geçerli K8s manifestleri", ["Deployment, Service,", "ConfigMap, StatefulSet…"], C["greenL"], C["green"], lsize=11)
    s.arrow(792, 202, 838, 232, color=C["green"])
    s.arrow(792, 325, 838, 256, color=C["green"])
    s.text(955, 190, "helm install", 12, C["green"], "700", mono=True)
    s.arrow(955, 286, 955, 318, color=C["green"])
    s.box(840, 320, 230, 56, "Kubernetes cluster", ["release: my-app"], C["tealL"], C["teal"], lsize=11)
    s.group(30, 410, 1040, 125, "Release geçmişi (helm history)", C["teal"], "#f5fdfe", dash=None)
    revs = [("1", "helm install", "chart kuruldu"), ("2", "helm upgrade", "v1.0.0'a yükseltildi"), ("3", "helm rollback 1", "1'e geri alındı")]
    for i, (r, c, d) in enumerate(revs):
        x = 60 + i * 260
        s.add(f'<circle cx="{x + 18}" cy="480" r="16" fill="{C["teal"]}"/>')
        s.text(x + 18, 485, r, 14, "#fff", "700")
        s.text(x + 44, 476, c, 13, C["ink"], "600", anchor="start", mono=True)
        s.text(x + 44, 495, d, 12, C["muted"], anchor="start")
        if i < 2:
            s.arrow(x + 210, 480, x + 254, 480, color=C["teal"])
    s.text(905, 470, "Helm 2: Tiller (cluster içi, fazla yetki)", 12, C["red"], "600")
    s.text(905, 492, "Helm 3: yalnızca helm binary", 12, C["green"], "600")
    s.save("helm-chart.svg")


# 11) Proje mimarisi -------------------------------------------------------
def proje():
    s = SVG(1100, 600, "Uygulamalı proje mimarisi")
    header(s, "Proje: mongo-express + MongoDB", "Tarayıcı → external service → mongo-express → internal service → MongoDB")
    s.box(30, 230, 150, 70, "Tarayıcı", ["minikube service …"], C["grayL"], C["gray"], lsize=11)
    s.group(210, 85, 860, 490, "minikube cluster (Bölüm B: namespace crash-course)", C["blue"], "#fbfcff")
    s.box(235, 215, 200, 100, "mongo-express-service", ["type: LoadBalancer", "port 8081", "nodePort 30000"], C["tealL"], C["teal"], tsize=13.5, lsize=11.5)
    s.arrow(182, 265, 233, 265, color=C["teal"])
    s.box(475, 215, 180, 100, "mongo-express pod", ["Deployment", "containerPort 8081"], C["orangeL"], C["orange"], tsize=13.5, lsize=11.5)
    s.arrow(437, 265, 473, 265, color=C["teal"])
    s.box(695, 215, 170, 100, "mongodb-service", ["ClusterIP (internal)", "27017 → 27017"], C["blueL"], C["blue"], tsize=13.5, lsize=11.5)
    s.arrow(657, 265, 693, 265, color=C["blue"])
    s.box(900, 215, 150, 100, "mongodb pod", ["Deployment", "Recreate (B)", "containerPort 27017"], C["orangeL"], C["orange"], tsize=13.5, lsize=11.5)
    s.arrow(867, 265, 898, 265, color=C["blue"])
    s.box(395, 410, 240, 110, "Secret: mongodb-secret", ["mongo-root-username", "mongo-root-password", "(base64)"], C["redL"], C["red"], tsize=13.5, lsize=11.5, mono_lines=True)
    s.box(645, 410, 230, 110, "ConfigMap", ["database_url: mongodb-service", "→ ME_CONFIG_MONGODB_SERVER"], C["blueL"], C["blue"], tsize=13.5, lsize=10.5, mono_lines=True)
    s.box(890, 410, 165, 110, "PVC mongo-data", ["1Gi (Bölüm B)", "/data/db"], C["greenL"], C["green"], tsize=13.5, lsize=11.5)
    s.arrow(515, 408, 545, 317, "env", C["red"], dash="5 4", lpos=0.5, loff=0, lanchor="end")
    s.arrow(600, 408, 940, 317, "MONGO_INITDB_ROOT_*", C["red"], dash="5 4", lpos=0.62, loff=-12, lanchor="end")
    s.arrow(720, 408, 620, 317, color=C["blue"], dash="5 4")
    s.arrow(972, 408, 985, 317, "volume", C["green"], dash="5 4", lpos=0.5, loff=0, lanchor="start")
    s.text(640, 130, "Oluşturma sırası: Secret → mongodb (Deployment+Service) → ConfigMap → mongo-express (Deployment+Service)", 12.5, C["ink"], "600")
    s.text(640, 155, "Bölüm B ekleri: namespace • PVC • Recreate • readinessProbe /readyz • envFrom app-config", 12.5, C["muted"])
    s.text(640, 555, "Yanıt aynı yoldan geri döner. Kesik çizgiler: yapılandırma/depolama referansları", 12, C["muted"])
    s.save("proje-mimarisi.svg")


def logo():
    import math
    cx, cy, r = 32, 32, 28
    pts = " ".join(f"{cx + r*math.cos(math.radians(-90 + i*360/7)):.2f},{cy + r*math.sin(math.radians(-90 + i*360/7)):.2f}" for i in range(7))
    spokes = []
    for i in range(7):
        a = math.radians(-90 + i * 360 / 7)
        spokes.append(f'<line x1="{cx}" y1="{cy}" x2="{cx + 17*math.cos(a):.2f}" y2="{cy + 17*math.sin(a):.2f}" stroke="#fff" stroke-width="3.2" stroke-linecap="round"/>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">'
           f'<title>Kubernetes Türkçe Rehber</title>'
           f'<polygon points="{pts}" fill="#326ce5" stroke="#fff" stroke-width="2" stroke-linejoin="round"/>'
           f'<circle cx="{cx}" cy="{cy}" r="13" fill="none" stroke="#fff" stroke-width="3.2"/>'
           + "".join(spokes) +
           f'<circle cx="{cx}" cy="{cy}" r="4.2" fill="#fff"/></svg>\n')
    with open(os.path.join(ROOT, "assets", "logo.svg"), "w") as f:
        f.write(svg)


if __name__ == "__main__":
    for fn in (cluster, deployment, namespace, probes, cmsecret, storage, sts, svc, ingress, helm, proje, logo):
        fn()
    print("diyagramlar üretildi:", sorted(os.listdir(OUT)))
