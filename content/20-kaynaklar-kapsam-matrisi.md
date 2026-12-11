# Kaynak Videolar ve Kapsam Matrisi

Bu ek, rehberin hangi kaynaklardan derlendiğini ve **her videonun her bölümünün** rehberde nerede işlendiğini gösterir. Böylece hiçbir konunun atlanmadığını ve tekrarlanan konuların tek bir yerde birleştirildiğini doğrulayabilirsiniz.

<!--TOC-->

## Kaynak videolar

| # | Video | Kanal | Süre | Yaklaşım |
|---|---|---|---|---|
| 1 | [Kubernetes Simply Explained](https://www.youtube.com/watch?v=Xv9dnKHO8tg) | TechWorld with Nana | 4:13 | Önce problemler, sonra bileşenler; desired state ve reconciliation |
| 2 | [Kubernetes Explained for Beginners](https://www.youtube.com/watch?v=o2zAj8WRNIY) | Anton Putra | 24:46 | Bir isteğin ve bir kaydın ("Sam") yolculuğunu animasyonlarla izleyen uçtan uca hikâye |
| 3 | [Kubernetes Zero to Hero: The Complete Beginner's Guide (2025 Edition)](https://www.youtube.com/watch?v=MTHGoGUFpvE) | Alta3 Research | 2:50:07 | CKA/CKAD odaklı, bol canlı demo |
| 4 | [Kubernetes Tutorial for Beginners [FULL COURSE in 4 Hours]](https://www.youtube.com/watch?v=X48VuDVv0do) | TechWorld with Nana | 3:36:55 | Kapsamlı kurs: bileşenler, demo proje, Ingress, Helm, volume, StatefulSet, Service |

Tüm videolar baştan sona incelendi (yalnızca belirli zaman damgalarından değil). Ekran görüntüleri eğitim amacıyla ve kaynak gösterilerek kullanılmıştır; tüm hakları ilgili içerik üreticilerine aittir.

## Birleştirme ilkesi

Bir konu birden fazla videoda işlendiğinde **küme birleşimi (set union)** uygulandı:

1. En açık ve en eksiksiz anlatım **ana omurga** olarak seçildi.
2. Diğer videolarda olup omurgada olmayan her bilgi, demo ve uyarı **eklendi**.
3. Aynı bilgi birden fazla yerde **tekrar edilmedi**; ilgili bölüme bağlantı verildi.
4. Teknik terimler İngilizce bırakıldı (pod, node, Deployment, Service…).

## Video 1 — Kubernetes Simply Explained (Nana)

| Video bölümü | Rehberdeki yeri |
|---|---|
| Container'ın tanımı | [1 · Container'lara kısa bir tekrar](01-kubernetes-nedir.html) |
| Problem 1: gece 3'te çöken container (self-healing) | [1 · Problemler](01-kubernetes-nedir.html), [7 · Self-healing](07-deployment-replicaset.html) |
| Problem 2: trafik artışı, 10 kopya, gece ölçek küçültme | [1 · Problemler](01-kubernetes-nedir.html), [7 · Ölçekleme](07-deployment-replicaset.html) |
| Problem 3: sunucu grubu, yerleştirme kararı | [1 · Problemler](01-kubernetes-nedir.html), [2 · Scheduler](02-mimari.html) |
| Pod, node, control plane | [2 · Cluster, node ve pod](02-mimari.html) |
| Desired state | [1 · Desired state ve reconciliation](01-kubernetes-nedir.html) |
| Reconciliation döngüsü (9→10, 12→10) | [1 · Desired state ve reconciliation](01-kubernetes-nedir.html) |
| "Her şey Kubernetes'e ne istediğinizi söylemenin yolu" | [1](01-kubernetes-nedir.html), [19 · Özet](19-ozet-ve-cheatsheet.html) |

## Video 2 — Kubernetes Explained for Beginners (Anton Putra)

| Video bölümü | Zaman | Rehberdeki yeri |
|---|---|---|
| The application problem | 0:00 | [1 · Problemler](01-kubernetes-nedir.html) |
| Containers | 0:56 | [1 · Container'lar](01-kubernetes-nedir.html) |
| Why Kubernetes | 1:33 | [1 · Tanım ve sundukları](01-kubernetes-nedir.html) |
| Control plane | 2:58 | [2 · Control plane, pod'un doğuşu](02-mimari.html) |
| Kubelet and networking | 4:26 | [2 · kubelet, cluster ağı](02-mimari.html) |
| Pods | 5:24 | [5 · Pod nedir?](05-pod-ve-kubectl.html) |
| Deployments and ReplicaSets | 6:06 | [7 · Katmanlar](07-deployment-replicaset.html) |
| Services | 7:42 | [14 · Service nedir?](14-service.html) |
| ConfigMaps and Secrets | 9:17 | [11](11-configmap-secret.html) |
| Volumes | 10:44 | [12 · PVC](12-volume-kalici-depolama.html) |
| StatefulSets | 11:40 | [13 · Depolama ve kalıcılık](13-statefulset.html) |
| Ways in (NodePort, LoadBalancer, Ingress, Gateway API) | 12:56 | [14 · Service türleri](14-service.html), [15 · Ingress API ve Gateway API](15-ingress.html) |
| Namespaces | 14:21 | [8](08-namespace.html), [18 · Bölüm B](18-uygulamali-proje.html) |
| Readiness | 15:18 | [10 · Gerçekçi bir readiness örneği](10-probes.html) |
| YAML basics | 16:08 | [4 · YAML temelleri](04-yaml-ve-manifest.html) |
| Labels | 16:58 | [6 · Selector'ler nesneleri nasıl bağlar?](06-labels-selectors.html) |
| Settings in YAML | 18:36 | [11 · envFrom](11-configmap-secret.html), [18 · Beş dosya, yedi nesne](18-uygulamali-proje.html) |
| Spec and status | 19:57 | [4 · spec ve status](04-yaml-ve-manifest.html) |
| Apply | 20:39 | [18 · Uygulamak ve durumu izlemek](18-uygulamali-proje.html) |
| Scale and replace | 21:29 | [18 · Test 1 ve Test 2](18-uygulamali-proje.html) |
| Database recovery | 22:31 | [18 · Test 3](18-uygulamali-proje.html) |
| Connect the pieces | 23:45 | [18 · Yedekler eskisinin yerini nasıl aldı?](18-uygulamali-proje.html) |

## Video 3 — Kubernetes Zero to Hero (Alta3 Research)

| Video bölümü | Zaman | Rehberdeki yeri |
|---|---|---|
| Giriş, K8s Architecture & Purpose | 0:00–21:02 | [1](01-kubernetes-nedir.html), [2 · Mimari](02-mimari.html), [3 · Kurulum](03-kurulum-minikube-kubectl.html) |
| YAML | 21:02 | [4 · YAML temelleri](04-yaml-ve-manifest.html) |
| Manifests | 24:52 | [4 · Manifest iskeleti, IaC, imperative/declarative](04-yaml-ve-manifest.html) |
| Making Pods | 28:55 | [5 · İlk pod](05-pod-ve-kubectl.html) |
| Namespaces | 34:00 | [8](08-namespace.html) |
| API Versioning | 38:58 | [4 · API sürümleri ve deprecation](04-yaml-ve-manifest.html) |
| Resource Monitoring | 41:43 | [9 · metrics-server ve kubectl top](09-kaynak-yonetimi.html) |
| Requests & Limits (ResourceQuota) | 44:56 | [9 · Requests/limits, ResourceQuota](09-kaynak-yonetimi.html) |
| Probes | 51:01 | [10](10-probes.html) |
| kubectl exec & cp | 58:20 | [5 · port-forward, exec, cp, "boşuna egzersiz"](05-pod-ve-kubectl.html) |
| ConfigMaps | 1:05:34 | [11 · ConfigMap oluşturmak](11-configmap-secret.html) |
| Volume Mounting (subPath) | 1:09:49 | [11 · ConfigMap'i volume olarak bağlamak](11-configmap-secret.html) |
| Secrets | 1:18:05 | [11 · Secret](11-configmap-secret.html) |
| Viewing Logs | 1:21:16 | [5 · Loglar](05-pod-ve-kubectl.html) |
| Labels | 1:28:11 | [6](06-labels-selectors.html) |
| Deployments (rolling update, rollback) | 1:36:01 | [7](07-deployment-replicaset.html) |
| Storage (StorageClass, PV, PVC, hostPath demo) | 1:52:34 | [12](12-volume-kalici-depolama.html) |
| Service Basics (expose, endpoints, busybox) | 2:08:12 | [14 · Uygulamalı: kubectl expose](14-service.html) |
| Network Policies | 2:15:08 | [16](16-network-policy.html) |
| Service Port vs. TargetPort | 2:26:29 | [14 · port ve targetPort](14-service.html) |
| ClusterIP Services (kube-proxy, round robin) | 2:29:19 | [14 · kube-proxy](14-service.html) |
| NodePort Services | 2:36:48 | [14 · NodePort](14-service.html) |
| LoadBalancer Services | 2:39:15 | [14 · LoadBalancer](14-service.html) |
| NodePort Service Demonstration | 2:41:00 | [14 · NodePort demo](14-service.html) |
| Continued Training (kapanış) | 2:45:14 | — (tanıtım; teknik içerik yok) |

## Video 4 — Kubernetes Tutorial for Beginners (Nana)

| Video bölümü | Zaman | Rehberdeki yeri |
|---|---|---|
| Course Overview | 0:00 | [Giriş](../index.html) |
| What is K8s | 2:18 | [1 · Tanım, HA/ölçeklenebilirlik/DR](01-kubernetes-nedir.html) |
| Main K8s Components | 5:20 | Her bileşen kendi bölümünde: [5 Pod](05-pod-ve-kubectl.html), [14 Service](14-service.html), [15 Ingress](15-ingress.html), [11 ConfigMap/Secret](11-configmap-secret.html), [12 Volume](12-volume-kalici-depolama.html), [7 Deployment](07-deployment-replicaset.html), [13 StatefulSet](13-statefulset.html) |
| K8s Architecture | 22:29 | [2 · Worker ve control plane bileşenleri, üretim kurulumu](02-mimari.html) |
| Minikube and kubectl – Local Setup | 34:47 | [3](03-kurulum-minikube-kubectl.html) |
| Main Kubectl Commands | 44:52 | [5](05-pod-ve-kubectl.html), [7 · Imperative Deployment, edit, delete](07-deployment-replicaset.html) |
| K8s YAML Configuration File (3 parça, status, etcd) | 1:02:03 | [4](04-yaml-ve-manifest.html), [6](06-labels-selectors.html), [7 · Deployment manifesti](07-deployment-replicaset.html) |
| Demo Project: MongoDB and MongoExpress | 1:16:16 | [18 · Bölüm A](18-uygulamali-proje.html) |
| Organizing your components with Namespaces | 1:46:16 | [8](08-namespace.html) |
| K8s Ingress explained | 2:01:52 | [15](15-ingress.html) |
| Helm – Package Manager | 2:24:17 | [17](17-helm.html) |
| Persisting Data in K8s with Volumes | 2:38:07 | [12](12-volume-kalici-depolama.html) |
| Deploying Stateful Apps with StatefulSet | 2:58:38 | [13](13-statefulset.html) |
| K8s Services explained | 3:13:43 | [14 · ClusterIP, multi-port, headless, NodePort, LoadBalancer](14-service.html) |

## Konu × Video matrisi

Hangi konunun hangi videolarda işlendiği (● ana kaynak, ○ ek bilgi alınan kaynak):

| Rehber bölümü | V1 | V2 | V3 | V4 |
|---|:-:|:-:|:-:|:-:|
| 1 · Kubernetes nedir? | ● | ○ | ○ | ○ |
| 2 · Mimari | ○ | ○ | ● | ● |
| 3 · Kurulum: minikube ve kubectl | | | ○ | ● |
| 4 · YAML ve manifest | | ○ | ● | ○ |
| 5 · Pod ve kubectl | | ○ | ● | ○ |
| 6 · Labels ve selectors | | ○ | ● | ○ |
| 7 · Deployment ve ReplicaSet | ○ | ○ | ● | ○ |
| 8 · Namespace | | ○ | ○ | ● |
| 9 · Kaynak yönetimi | | | ● | |
| 10 · Probes | | ● | ● | |
| 11 · ConfigMap ve Secret | | ○ | ● | ○ |
| 12 · Volume ve kalıcı depolama | | ○ | ● | ● |
| 13 · StatefulSet | | ○ | | ● |
| 14 · Service | | ○ | ● | ● |
| 15 · Ingress | | ○ | | ● |
| 16 · NetworkPolicy | | | ● | |
| 17 · Helm | | | | ● |
| 18 · Uygulamalı proje | | ● | | ● |

## Görsellerin listesi

Videolardan alınan tüm ekran görüntüleri `assets/frames/` klasöründedir; adlandırma `v<video-no>-<konu>.jpg` biçimindedir ve her birinin altında kaynak video ile zaman damgası belirtilmiştir. Kendi hazırladığımız diyagramlar `assets/diagrams/` klasöründe SVG olarak bulunur; sayfalardaki akış şemaları ise Mermaid ile çizilmiştir.
