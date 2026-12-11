# Kubernetes Türkçe Rehber

**Sıfırdan uygulamalı seviyeye, tekrarsız ve tek parça bir Kubernetes eğitimi.**

Bu rehber, YouTube'daki dört kapsamlı Kubernetes eğitim videosunun (toplam ~7 saat) **tamamı** incelenerek hazırlandı. Videoların her biri bazı konuları farklı derinlikte anlatıyor: biri problemlerden yola çıkıyor, biri animasyonlarla bir isteğin yolculuğunu adım adım gösteriyor, biri CKA/CKAD sınavlarına yönelik bol demo yapıyor, biri de 4 saatlik tam bir kurs. Burada bu dört kaynağı **küme birleşimi (set union)** mantığıyla birleştirdik:

- Her konu **yalnızca bir kez**, en uygun yerde anlatılır.
- Aynı konu birden çok videoda geçiyorsa en açık anlatım temel alınır, diğer videolardaki **eksik ayrıntılar, komutlar, YAML örnekleri ve uç durumlar** bu anlatıma eklenir.
- Teknik kavramlar (`pod`, `node`, `deployment`, `service`, `kubectl`…) bilinçli olarak **İngilizce** bırakılmıştır; çünkü dokümantasyonda, hata mesajlarında ve iş ilanlarında hep bu adlarla karşınıza çıkacaklar.

!!! info "Nasıl kullanmalı?"
    Kubernetes'e yeniyseniz bölümleri **sırayla** okuyun; her bölüm bir öncekinin üzerine kurulur. Biraz deneyimliyseniz üstteki arama kutusunu (`/` kısayolu) ya da soldaki menüyü kullanarak doğrudan ihtiyacınız olan konuya atlayabilirsiniz. Tüm kod bloklarının sağ üstünde **Kopyala** düğmesi vardır; görsellere ve diyagramlara tıklayarak büyütebilirsiniz.

## Ön koşullar

- Temel Linux komut satırı bilgisi (`cd`, `ls`, `cat`, `curl`).
- Container kavramına kabaca aşinalık (Docker ile bir `docker run` yapmış olmak yeterli; ilk bölümde kısa bir tekrar var).
- Uygulamalar için: bilgisayarınızda **minikube** ve **kubectl** (kurulum [3. bölümde](chapters/03-kurulum-minikube-kubectl.html)).

## Öğrenme yolu

```mermaid
flowchart LR
  A[Temeller<br/>Bölüm 1-4] --> B[Çekirdek nesneler<br/>Pod, Label, Deployment<br/>Bölüm 5-7]
  B --> C[Düzen ve kaynaklar<br/>Namespace, Quota, Probe<br/>Bölüm 8-10]
  C --> D[Yapılandırma ve veri<br/>ConfigMap, Secret, Volume, StatefulSet<br/>Bölüm 11-13]
  D --> E[Ağ<br/>Service, Ingress, NetworkPolicy<br/>Bölüm 14-16]
  E --> F[Ekosistem ve pratik<br/>Helm, Uçtan uca proje<br/>Bölüm 17-18]
```

## Bölümler

<!--CARDS-->

## Kaynak videolar

| # | Video | Kanal | Süre |
|---|-------|-------|------|
| 1 | [Kubernetes Simply Explained](https://www.youtube.com/watch?v=Xv9dnKHO8tg) | TechWorld with Nana | 4:13 |
| 2 | [Kubernetes Explained for Beginners](https://www.youtube.com/watch?v=o2zAj8WRNIY) | Anton Putra | 24:46 |
| 3 | [Kubernetes Zero to Hero: The Complete Beginner's Guide (2025 Edition)](https://www.youtube.com/watch?v=MTHGoGUFpvE) | Alta3 Research | 2:50:07 |
| 4 | [Kubernetes Tutorial for Beginners [FULL COURSE in 4 Hours]](https://www.youtube.com/watch?v=X48VuDVv0do) | TechWorld with Nana | 3:36:55 |

Hangi videonun hangi bölümde işlendiğini görmek için [Kaynak Videolar ve Kapsam Matrisi](chapters/20-kaynaklar-kapsam-matrisi.html) ekine bakın. Videolardan alınan ekran görüntüleri yalnızca eğitim amaçlı, kaynak gösterilerek kullanılmıştır; tüm hakları ilgili içerik üreticilerine aittir.
