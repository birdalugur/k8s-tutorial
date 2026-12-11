# Özet ve Cheat Sheet

Tüm rehberin tek sayfalık özeti: kavramlar, nesneler ve en sık kullanılan komutlar. Ayrıntı için her satırdaki bölüme dönün.

<!--TOC-->

## Tek cümlede Kubernetes

Kubernetes, uygulamanızın doğru sayıda **sağlıklı kopyasını** birçok makinede çalışır tutan bir yöneticidir: siz **ne istediğinizi bildirirsiniz** (desired state), o da gerçekliği sürekli bununla karşılaştırıp farkı kapatır (**reconciliation**). Service'ler, Deployment'lar, tüm o YAML yapılandırması… hepsi Kubernetes'e ne istediğinizi söylemenin farklı yollarıdır. ([Bölüm 1](01-kubernetes-nedir.html))

## Kavram haritası

```mermaid
flowchart TB
    subgraph CP["Control plane"]
      API[API server] --- ETCD[(etcd)]
      API --- SCH[Scheduler]
      API --- CM[Controller manager]
    end
    subgraph W["Worker node"]
      KL[kubelet] --- CR[Container runtime]
      KP[kube-proxy]
    end
    API --> KL
    DEP[Deployment] --> RS[ReplicaSet] --> POD[Pod] --> C[Container]
    STS[StatefulSet] --> POD
    SVC[Service] -. selector/label .-> POD
    ING[Ingress] --> SVC
    CMAP[ConfigMap] -. env/volume .-> POD
    SEC[Secret] -. env/volume .-> POD
    PVC[PVC] --> PV[PV] --> SC[StorageClass]
    POD -. volume .-> PVC
    NP[NetworkPolicy] -. podSelector .-> POD
```

## Nesneler bir bakışta

| Nesne | Ne işe yarar? | Namespaced? | Bölüm |
|---|---|---|---|
| **Pod** | Bir veya daha fazla container'ın en küçük dağıtım birimi; ephemeral, kendi IP'si var | Evet | [5](05-pod-ve-kubectl.html) |
| **ReplicaSet** | İstenen sayıda özdeş pod'u çalışır tutar | Evet | [7](07-deployment-replicaset.html) |
| **Deployment** | ReplicaSet'leri yönetir: ölçekleme, rolling update, rollback | Evet | [7](07-deployment-replicaset.html) |
| **StatefulSet** | Sabit kimlikli (ordinal ad, DNS, kendi PVC'si) pod'lar | Evet | [13](13-statefulset.html) |
| **Service** | Pod grubuna kararlı IP + DNS + load balancing | Evet | [14](14-service.html) |
| **Ingress** | Alan adı/path tabanlı HTTP(S) yönlendirme kuralları | Evet | [15](15-ingress.html) |
| **ConfigMap** | Gizli olmayan yapılandırma (key-value, dosya) | Evet | [11](11-configmap-secret.html) |
| **Secret** | Gizli yapılandırma (base64, **şifreli değil**) | Evet | [11](11-configmap-secret.html) |
| **PersistentVolume** | Gerçek depolamaya arayüz olan cluster kaynağı | **Hayır** | [12](12-volume-kalici-depolama.html) |
| **PersistentVolumeClaim** | Depolama talebi; bir PV'ye 1:1 bağlanır | Evet | [12](12-volume-kalici-depolama.html) |
| **StorageClass** | PV'leri dinamik olarak oluşturur (provisioner) | **Hayır** | [12](12-volume-kalici-depolama.html) |
| **Namespace** | Cluster içinde sanal cluster; isim alanı | **Hayır** | [8](08-namespace.html) |
| **ResourceQuota** | Namespace bazında kaynak sınırları | Evet | [9](09-kaynak-yonetimi.html) |
| **NetworkPolicy** | Pod'ların ingress/egress trafiğini kısıtlar | Evet | [16](16-network-policy.html) |
| **Node** | Pod'ların çalıştığı makine | **Hayır** | [2](02-mimari.html) |

## kubectl cheat sheet

### Cluster ve bağlam

```bash
kubectl cluster-info
kubectl get nodes -o wide
kubectl config get-contexts
kubectl config use-context <context>
kubectl config set-context --current --namespace=<ns>   # ya da: kubens <ns>
kubectl api-resources --namespaced=true                 # namespaced kaynaklar (false: olmayanlar)
kubectl api-resources | grep -i flowcontrol             # bir kaynağın API sürümü
minikube start | status | stop | delete | dashboard | addons list
```

### Okumak

```bash
kubectl get pods                           # -o wide | -o yaml | --show-labels | -w (watch)
kubectl get all                            # -n <ns> | -A (tüm namespace'ler)
kubectl get pods -L app                    # label'ı sütun olarak göster
kubectl get pods -l app=nginx              # label selector ile filtrele
kubectl describe pod <pod>                 # olaylar (Events), durum, hatalar
kubectl logs <pod> [-c <container>] [-f]   # loglar
kubectl top nodes | pods                   # metrics-server gerekir
kubectl get endpoints <svc>
kubectl explain deployment.spec.strategy   # alan dokümantasyonu
```

### Oluşturmak ve değiştirmek

```bash
kubectl apply -f <dosya.yaml | dizin/>     # declarative: oluştur veya güncelle
kubectl create deployment nginx-depl --image=nginx
kubectl run client --image=busybox -- sleep 3600
kubectl create namespace <ns>
kubectl create configmap <ad> --from-file=<dosya> | --from-literal=k=v
kubectl create secret generic <ad> --from-literal=password=<değer>
kubectl expose deployment <ad> --port=80 [--type=NodePort]
kubectl edit deployment <ad>
kubectl scale deployment <ad> --replicas=3
kubectl label pod <pod> env=prod [--overwrite] | kubectl label pod <pod> env-
kubectl get pod <pod> -o yaml > pod.yaml   # mevcut nesneden manifest
```

### Rollout

```bash
kubectl rollout status deployment/<ad>
kubectl rollout history deployment/<ad>
kubectl rollout undo deployment/<ad> [--to-revision=N]
```

### Erişim ve hata ayıklama

```bash
kubectl port-forward pod/<pod> 8080:80      # veya service/<svc>
kubectl exec -it <pod> -- sh                # -c <container>
kubectl exec <pod> -- env
kubectl cp ./nginx.conf <pod>:/etc/nginx/nginx.conf
minikube service <svc>                      # LoadBalancer/NodePort'u tarayıcıda aç
```

### Silmek

```bash
kubectl delete -f <dosya.yaml>
kubectl delete pod <pod> | deployment <ad> | svc <ad>
kubectl delete namespace <ns>              # içindeki her şeyle birlikte!
```

## Helm cheat sheet

```bash
helm search hub <kelime>         # Artifact Hub
helm repo add <ad> <url> && helm repo update
helm install <release> <chart> [-f my-values.yaml] [--set key=value]
helm upgrade <release> <chart>
helm rollback <release> <revizyon>
helm history <release>
helm list
helm uninstall <release>
```

## Manifest iskeleti (hafıza kartı)

```yaml
apiVersion: apps/v1          # kaynağın API grubu/sürümü
kind: Deployment             # nesne türü
metadata:                    # ad, namespace, label'lar
  name: web
  labels: {app: web}
spec:                        # desired state (status'u cluster yazar)
  replicas: 3
  selector: {matchLabels: {app: web}}     # ⟵ template label'ı ile eşleşmeli
  template:
    metadata: {labels: {app: web}}
    spec:
      containers:
      - name: web
        image: nginx:1.25
        ports: [{containerPort: 80}]
        resources:
          requests: {cpu: 100m, memory: 128Mi}
          limits:   {cpu: 500m, memory: 256Mi}
        readinessProbe: {httpGet: {path: /, port: 80}, periodSeconds: 5}
        livenessProbe:  {httpGet: {path: /, port: 80}, periodSeconds: 10}
---
apiVersion: v1
kind: Service
metadata: {name: web}
spec:
  selector: {app: web}                    # ⟵ aynı label
  ports: [{port: 80, targetPort: 80}]     # port keyfi, targetPort = containerPort
```

## Altın kurallar

1. **Pod'ları elle yönetmeyin**; Deployment (stateless) veya StatefulSet (stateful) kullanın.
2. **Label'lar her şeyi birbirine bağlar**: Deployment selector'ı, pod template'i ve Service selector'ı aynı label'ı kullanmalı. Service selector'ındaki bir yazım hatası **hata vermez**, sadece endpoint'siz bir Service oluşturur.
3. **`port` keyfidir, `targetPort` container'ın dinlediği port olmalıdır.**
4. **Secret'lar şifreli değildir**: RBAC ve etcd encryption at rest ile koruyun; Secret manifestini Git'e koymayın.
5. **Referans verilen nesneleri önce oluşturun**: Secret/ConfigMap → Deployment.
6. **ConfigMap, Secret ve PVC, onları kullanan pod ile aynı namespace'te olmalı**; PV ve StorageClass namespace'e ait değildir.
7. **mountPath mevcut dizinin üzerine yazar**; tek dosya için `subPath` kullanın.
8. **Running ≠ Ready**: trafik yalnızca readiness probe'u geçen pod'lara gider; liveness başarısızsa kubelet container'ı yeniden başlatır.
9. **Kubernetes verinizi yönetmez**: PVC yedek değildir; StatefulSet veriyi replike etmez.
10. **NodePort test içindir**; production'da Ingress veya LoadBalancer kullanın.
11. **Namespace bir güvenlik sınırı değildir**; pod'lar arası trafiği NetworkPolicy ile kısıtlayın.
12. **Manifestleri Git'te saklayın** (Infrastructure as Code) ve API deprecation'larını takip edin.
