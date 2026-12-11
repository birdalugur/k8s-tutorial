#!/usr/bin/env python3
"""
Kubernetes Türkçe Rehber — statik site üretici.

content/*.md  ->  chapters/*.html  +  index.html  +  assets/js/search-index.js

GitHub Pages için build GEREKMEZ: üretilmiş HTML dosyaları repoda tutulur.
İçerikte değişiklik yaptıysanız yeniden üretmek için:
    pip install markdown pygments
    python3 tools/build.py
"""
import html, json, re, sys
from pathlib import Path
import markdown

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
OUT = ROOT / "chapters"
SITE_TITLE = "Kubernetes Türkçe Rehber"

# (slug, kısa başlık, açıklama)
CHAPTERS = [
    ("01-kubernetes-nedir", "Kubernetes Nedir ve Neden Var?", "Container'lar, orchestration ihtiyacı, desired state ve reconciliation"),
    ("02-mimari", "Kubernetes Mimarisi", "Cluster, node, control plane, worker node bileşenleri ve bir pod'un doğuşu"),
    ("03-kurulum-minikube-kubectl", "Yerel Kurulum: minikube ve kubectl", "Tek node'lu yerel cluster, kubectl ve kubeconfig"),
    ("04-yaml-ve-manifest", "YAML ve Manifest Anatomisi", "YAML söz dizimi, apiVersion/kind/metadata/spec/status, API sürümleri"),
    ("05-pod-ve-kubectl", "Pod ve Temel kubectl Komutları", "Pod yaşam döngüsü, get/describe/logs/exec/cp/port-forward/delete"),
    ("06-labels-selectors", "Labels ve Selectors", "Nesneleri etiketleme, seçme ve birbirine bağlama"),
    ("07-deployment-replicaset", "Deployment ve ReplicaSet", "Replikasyon, ölçekleme, self-healing, rolling update ve rollback"),
    ("08-namespace", "Namespace", "Kaynakları gruplama, varsayılan namespace'ler, kullanım senaryoları"),
    ("09-kaynak-yonetimi", "Kaynak Yönetimi", "kubectl top, requests & limits, ResourceQuota"),
    ("10-probes", "Probe'lar: Liveness ve Readiness", "Running ile Ready farkı, sağlık kontrolleri ve parametreleri"),
    ("11-configmap-secret", "ConfigMap ve Secret", "Harici yapılandırma, env ve volume olarak bağlama, subPath, base64"),
    ("12-volume-kalici-depolama", "Volume ve Kalıcı Depolama", "Volume, PersistentVolume, PVC, StorageClass"),
    ("13-statefulset", "StatefulSet", "Stateful uygulamalar, sticky identity, sıralı pod'lar"),
    ("14-service", "Service ve Cluster İçi Ağ", "ClusterIP, Headless, NodePort, LoadBalancer, kube-proxy, DNS"),
    ("15-ingress", "Ingress", "Alan adı ve yol tabanlı yönlendirme, Ingress controller, TLS"),
    ("16-network-policy", "NetworkPolicy", "Pod'lar arası trafiği kısıtlamak, default deny"),
    ("17-helm", "Helm", "Paket yöneticisi, chart yapısı, templating, release yönetimi"),
    ("18-uygulamali-proje", "Uygulamalı Proje: Web Uygulaması + MongoDB", "Uçtan uca kurulum ve dayanıklılık testleri"),
    ("19-ozet-ve-cheatsheet", "Özet ve kubectl Cheat Sheet", "Tüm komutlar ve kavramların hızlı tekrarı"),
    ("20-kaynaklar-kapsam-matrisi", "Kaynak Videolar ve Kapsam Matrisi", "Hangi videonun hangi bölümde işlendiği"),
]

TR = str.maketrans({"ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u", "Ç": "c", "Ğ": "g", "İ": "i", "Ö": "o", "Ş": "s", "Ü": "u"})

def slugify(value, separator="-"):
    value = value.translate(TR).lower()
    value = re.sub(r"<[^>]+>", "", value)
    value = re.sub(r"[^a-z0-9\s-]", "", value)
    return re.sub(r"[\s-]+", separator, value).strip(separator)

def md_to_html(text):
    md = markdown.Markdown(extensions=[
        "fenced_code", "tables", "attr_list", "admonition", "md_in_html", "sane_lists",
        "toc"], extension_configs={"toc": {"slugify": slugify, "permalink": "#", "permalink_class": "headerlink", "toc_depth": "2-3"}})
    out = md.convert(text)
    toks = md.toc_tokens
    # mermaid blokları
    out = re.sub(r'<pre><code class="language-mermaid">(.*?)</code></pre>', r'<pre class="mermaid">\1</pre>', out, flags=re.S)
    # tek başına duran görseller -> figure + figcaption
    def fig(m):
        attrs = m.group(1)
        alt = re.search(r'alt="([^"]*)"', attrs); src = re.search(r'src="([^"]*)"', attrs); title = re.search(r'title="([^"]*)"', attrs)
        alt = alt.group(1) if alt else ""; title = title.group(1) if title else ""
        srcline = f'<span class="figsrc">{title}</span>' if title else ""
        return f'<figure><img src="{src.group(1)}" alt="{alt}" loading="lazy"><figcaption>{alt}{srcline}</figcaption></figure>'
    out = re.sub(r"<p>\s*<img([^>]*)/?>\s*</p>", fig, out)
    return out, toks

def strip_tags(s):
    s = re.sub(r'<pre class="mermaid">.*?</pre>', " ", s, flags=re.S)
    s = re.sub(r'<a class="headerlink"[^>]*>.*?</a>', "", s)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()

def head(title, root):
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="Dört kapsamlı videodan derlenmiş, tekrarsız ve Türkçe Kubernetes rehberi.">
<link rel="icon" href="{root}assets/logo.svg" type="image/svg+xml">
<script>(function(){{try{{var t=localStorage.getItem('k8s-tr-theme');if(!t)t=window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';document.documentElement.setAttribute('data-theme',t);}}catch(e){{}}}})();</script>
<link id="hljs-theme" rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@highlightjs/cdn-assets@11.9.0/styles/github.min.css">
<link rel="stylesheet" href="{root}assets/css/style.css">
</head>"""

def topbar(root):
    return f"""<div id="progress"></div>
<header class="topbar">
  <button class="icon-btn" id="side-toggle" title="Menüyü aç/kapat" aria-label="Menü">☰</button>
  <a class="brand" href="{root}index.html"><img src="{root}assets/logo.svg" alt=""><span>{SITE_TITLE}<small>Sıfırdan uygulamalı Kubernetes</small></span></a>
  <div class="search-wrap"><input id="search" type="search" placeholder="Tüm bölümlerde ara… (ör. readiness, PVC, NodePort)" autocomplete="off" aria-label="Ara"><span class="kbd">/</span><div id="results"></div></div>
  <button class="icon-btn" id="theme-toggle" title="Tema değiştir" aria-label="Tema">🌙</button>
  <a class="icon-btn" href="https://github.com/" id="gh-link" title="GitHub" aria-label="GitHub" style="display:none">⌂</a>
</header>"""

def sidebar(root, current, tocs):
    items = [f'<div class="nav-ch{" current" if current == "index" else ""}"><div class="nav-row"><span style="width:26px"></span><a href="{root}index.html">🏠 Başlangıç</a></div></div>']
    for i, (slug, title, _) in enumerate(CHAPTERS, 1):
        subs = "".join(f'<a href="{root}chapters/{slug}.html#{t["id"]}">{html.escape(strip_tags(t["name"]))}</a>' for t in tocs.get(slug, []))
        num = f"{i:02d}" if i < len(CHAPTERS) else "Ek"
        cls = "nav-ch" + (" current" if slug == current else "")
        items.append(f'<div class="{cls}"><div class="nav-row"><button class="nav-toggle" aria-label="Alt başlıklar">▸</button><a href="{root}chapters/{slug}.html">{num}. {html.escape(title)}</a></div><div class="nav-sub">{subs}</div></div>')
    return '<aside class="sidebar"><nav>' + "".join(items) + "</nav></aside>"

def foot(root):
    return f"""<div id="lightbox"><div class="lb-inner"></div><div class="lb-cap"></div></div>
<button class="icon-btn" id="backtop" title="Başa dön">↑</button>
<script src="https://cdn.jsdelivr.net/npm/@highlightjs/cdn-assets@11.9.0/highlight.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/@highlightjs/cdn-assets@11.9.0/languages/yaml.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/@highlightjs/cdn-assets@11.9.0/languages/bash.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"></script>
<script src="{root}assets/js/search-index.js"></script>
<script src="{root}assets/js/app.js"></script>
</body>
</html>"""

def main():
    pages, tocs, index = {}, {}, []
    for slug, title, desc in CHAPTERS:
        src = CONTENT / f"{slug}.md"
        if not src.exists():
            print("EKSİK:", src); sys.exit(1)
        body, toks = md_to_html(src.read_text(encoding="utf-8"))
        h2s = []
        for t in toks:
            if t["level"] == 1:
                h2s.extend(t["children"])
            elif t["level"] == 2:
                h2s.append(t)
        tocs[slug] = h2s
        pages[slug] = body
        # arama indeksi: bölüm bazında (h2)
        parts = re.split(r'(<h2 id="[^"]+">.*?</h2>)', body, flags=re.S)
        cur_id, cur_title, buf = "", title, []
        def flush():
            txt = strip_tags("".join(buf))
            if txt:
                index.append({"c": title, "t": strip_tags(cur_title), "u": f"chapters/{slug}.html" + (f"#{cur_id}" if cur_id else ""), "x": txt[:6000]})
        for p in parts:
            m = re.match(r'<h2 id="([^"]+)">(.*?)</h2>', p, flags=re.S)
            if m:
                flush(); cur_id, cur_title, buf = m.group(1), m.group(2), []
            else:
                buf.append(p)
        flush()

    OUT.mkdir(exist_ok=True)
    for i, (slug, title, desc) in enumerate(CHAPTERS):
        root = "../"
        prev_ = CHAPTERS[i - 1] if i > 0 else None
        next_ = CHAPTERS[i + 1] if i + 1 < len(CHAPTERS) else None
        pager = '<nav class="pager">'
        pager += (f'<a class="prev" href="{prev_[0]}.html"><small>← Önceki bölüm</small>{html.escape(prev_[1])}</a>' if prev_ else f'<a class="prev" href="../index.html"><small>← Başlangıç</small>Ana sayfa</a>')
        pager += (f'<a class="next" href="{next_[0]}.html"><small>Sonraki bölüm →</small>{html.escape(next_[1])}</a>' if next_ else '<span></span>')
        pager += "</nav>"
        local = "".join(f'<li><a href="#{t["id"]}">{html.escape(strip_tags(t["name"]))}</a></li>' for t in tocs[slug])
        badge = f"Bölüm {i+1:02d}" if i + 1 < len(CHAPTERS) else "Ek"
        doc = (head(f"{title} — {SITE_TITLE}", root) + f'\n<body data-root="{root}">' + topbar(root) + sidebar(root, slug, tocs)
               + f'<main><article><span class="chapter-badge">{badge}</span>'
               + pages[slug].replace("<!--TOC-->", f'<div class="toc-local"><b>Bu bölümde</b><ul>{local}</ul></div>', 1)
               + pager + f'<footer class="site">{SITE_TITLE} · 4 videodan derlenmiş, tekrarsız eğitim içeriği</footer></article></main>' + foot(root))
        (OUT / f"{slug}.html").write_text(doc, encoding="utf-8")

    # ana sayfa
    home_md = (CONTENT / "index.md").read_text(encoding="utf-8")
    home_html, _ = md_to_html(home_md)
    cards = "".join(f'<a class="card" href="chapters/{s}.html"><span class="num">{("Bölüm %02d" % (i+1)) if i + 1 < len(CHAPTERS) else "Ek"}</span><b>{html.escape(t)}</b><span>{html.escape(d)}</span></a>' for i, (s, t, d) in enumerate(CHAPTERS))
    home_html = home_html.replace("<!--CARDS-->", f'<div class="cards">{cards}</div>')
    home = (head(SITE_TITLE, "./") + '\n<body data-root="./">' + topbar("./") + sidebar("./", "index", tocs)
            + f'<main><article class="hero">{home_html}<nav class="pager"><span></span><a class="next" href="chapters/{CHAPTERS[0][0]}.html"><small>Başla →</small>{html.escape(CHAPTERS[0][1])}</a></nav><footer class="site">{SITE_TITLE}</footer></article></main>' + foot("./"))
    (ROOT / "index.html").write_text(home, encoding="utf-8")
    index.insert(0, {"c": "Başlangıç", "t": SITE_TITLE, "u": "index.html", "x": strip_tags(home_html)[:3000]})
    (ROOT / "assets/js/search-index.js").write_text("window.SEARCH_INDEX = " + json.dumps(index, ensure_ascii=False) + ";\n", encoding="utf-8")
    print(f"{len(CHAPTERS)} bölüm + index.html üretildi; arama indeksi {len(index)} kayıt.")

if __name__ == "__main__":
    main()
