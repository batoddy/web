from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import User
from jobs.models import Job, Proposal, Rating


class Command(BaseCommand):
    help = "Wipes all Job/Proposal/Message/Rating rows and recreates a realistic demo dataset matching the current schema."

    def handle(self, *args, **options):
        deleted_count = Job.objects.count()
        Job.objects.all().delete()
        self.stdout.write(f"Silindi: {deleted_count} ilan (ilişkili teklif/mesaj/değerlendirmelerle birlikte).")

        users = {u.username: u for u in User.objects.all()}

        def user(username):
            u = users.get(username)
            if u is None:
                self.stdout.write(self.style.WARNING(f"Kullanıcı bulunamadı, atlanıyor: {username}"))
            return u

        with transaction.atomic():
            self._seed(user)

        self.stdout.write(self.style.SUCCESS(f"Tamamlandı: {Job.objects.count()} yeni ilan oluşturuldu."))

    def _seed(self, user):
        testmusteri = user("testmusteri")
        aysemusteri2 = user("aysemusteri2")
        aysemusteri3 = user("aysemusteri3")
        aysemusteri4 = user("aysemusteri4")
        batuhan = user("batuhan")
        testusta = user("testusta")
        safd = user("safd")
        asdf = user("asdf")

        # 1. Open, no proposals yet — empty-state / fresh-listing demo.
        if testmusteri:
            Job.objects.create(
                customer=testmusteri,
                title="Salon avizesi takılacak",
                description="Yeni aldığımız avizeyi salon tavanına monte edecek birine ihtiyacımız var. Tavanda mevcut bir aydınlatma noktası var.",
                category="elektrik",
                subcategory="Aydınlatma",
                location="Kadıköy, Moda",
                available_dates=["2026-07-18", "2026-07-19", "2026-07-22"],
                status=Job.Status.OPEN,
            )

        # 2. Open, two pending proposals — proposal-comparison demo.
        if aysemusteri2:
            job2 = Job.objects.create(
                customer=aysemusteri2,
                title="Mutfak bataryası damlıyor",
                description="Mutfak lavabosu bataryası sürekli damlatıyor, contası değişecek ya da batarya yenilenecek.",
                category="tesisat",
                subcategory="Musluk & Batarya",
                location="Üsküdar, Bulgurlu",
                available_dates=["2026-07-21", "2026-07-24"],
                status=Job.Status.OPEN,
            )
            if safd:
                Proposal.objects.create(
                    job=job2, provider=safd, price=450,
                    proposed_date="2026-07-21", proposed_time="10:00", duration_hours=1,
                    message="Bu tür arızaları sık yapıyorum, aynı gün halledebilirim.",
                )
            if asdf:
                Proposal.objects.create(
                    job=job2, provider=asdf, price=500,
                    proposed_date="2026-07-24", proposed_time="15:30", duration_hours=1.5,
                    message="Batarya yenilemesi öneririm, garanti veriyorum.",
                )

        # 3. Open, single proposal.
        if batuhan:
            job3 = Job.objects.create(
                customer=batuhan,
                title="Yatak odası boyanacak",
                description="Yaklaşık 14 metrekare yatak odası tek renk boyanacak, boya bizde mevcut.",
                category="boya",
                subcategory="İç Mekan Boya",
                location="Beşiktaş, Levent",
                available_dates=["2026-07-25", "2026-07-26", "2026-07-27"],
                status=Job.Status.OPEN,
            )
            if asdf:
                Proposal.objects.create(
                    job=job3, provider=asdf, price=1800,
                    proposed_date="2026-07-26", proposed_time="09:00", duration_hours=6,
                    message="Malzeme dahil fiyat verebilirim, istersen ayrı da konuşuruz.",
                )

        # 4. Open, no proposals — plain empty state.
        if aysemusteri3:
            Job.objects.create(
                customer=aysemusteri3,
                title="Taşınma sonrası temizlik",
                description="3+1 daire taşınma sonrası detaylı temizlenecek, cam ve mutfak dolapları dahil.",
                category="temizlik",
                subcategory="Genel Temizlik",
                location="Şişli, Mecidiyeköy",
                available_dates=["2026-07-19"],
                status=Job.Status.OPEN,
            )

        # 5 & 6. Two ACTIVE jobs on the same provider with non-overlapping dates —
        # demonstrates a provider holding multiple jobs at once (no single-job lock).
        if testmusteri and testusta:
            job5 = Job.objects.create(
                customer=testmusteri,
                title="Priz değişimi ve yeni priz tesisatı",
                description="Salonda 3 priz değişecek, çalışma odasına da 2 yeni priz çekilecek.",
                category="elektrik",
                subcategory="Priz & Anahtar",
                location="Kadıköy, Moda",
                available_dates=["2026-07-20", "2026-07-23"],
                status=Job.Status.ACTIVE,
                provider=testusta,
            )
            Proposal.objects.create(
                job=job5, provider=testusta, price=800,
                proposed_date="2026-07-20", proposed_time="10:00", duration_hours=2,
                message="Uygun, aynı gün gelebilirim.", status=Proposal.Status.ACCEPTED,
            )

        if aysemusteri2 and testusta:
            job6 = Job.objects.create(
                customer=aysemusteri2,
                title="Kaçak akım rölesi arızası",
                description="Sigortalar sık sık atıyor, kaçak akım rölesinin kontrol edilmesi gerekiyor.",
                category="elektrik",
                subcategory="Sigorta & Pano",
                location="Üsküdar, Bulgurlu",
                available_dates=["2026-08-05", "2026-08-06"],
                status=Job.Status.ACTIVE,
                provider=testusta,
            )
            Proposal.objects.create(
                job=job6, provider=testusta, price=650,
                proposed_date="2026-08-05", proposed_time="14:00", duration_hours=1.5,
                message="Röleyi kontrol edip gerekirse değiştiririm.", status=Proposal.Status.ACCEPTED,
            )

        # 7 & 8. Completed jobs with ratings — rating-flow demo.
        if batuhan and safd:
            job7 = Job.objects.create(
                customer=batuhan,
                title="Kombi bakımı yapıldı",
                description="Yıllık kombi bakımı ve verim kontrolü yapılacaktı.",
                category="tesisat",
                subcategory="Kombi & Isıtma",
                location="Beşiktaş, Levent",
                available_dates=["2026-07-10"],
                status=Job.Status.COMPLETED,
                provider=safd,
            )
            Proposal.objects.create(
                job=job7, provider=safd, price=550,
                proposed_date="2026-07-10", proposed_time="11:00", duration_hours=1,
                status=Proposal.Status.ACCEPTED,
            )
            Rating.objects.create(job=job7, customer=batuhan, provider=safd, score=5, comment="Çok titiz çalıştı, zamanında geldi.")

        if aysemusteri4 and asdf:
            job8 = Job.objects.create(
                customer=aysemusteri4,
                title="Salon boyandı",
                description="Salon ve koridor aynı renk boyanacaktı.",
                category="boya",
                subcategory="İç Mekan Boya",
                location="Fatih, Aksaray",
                available_dates=["2026-07-08", "2026-07-09"],
                status=Job.Status.COMPLETED,
                provider=asdf,
            )
            Proposal.objects.create(
                job=job8, provider=asdf, price=2100,
                proposed_date="2026-07-08", proposed_time="09:00", duration_hours=8,
                status=Proposal.Status.ACCEPTED,
            )
            Rating.objects.create(job=job8, customer=aysemusteri4, provider=asdf, score=4, comment="İşçilik iyiydi, biraz geç bitti.")

        # 9. Cancelled — lifecycle-state demo.
        if testmusteri:
            Job.objects.create(
                customer=testmusteri,
                title="Evden eve nakliyat",
                description="2+1 daireden 3+1 daireye taşınma, asansörlü taşıma gerekiyor.",
                category="nakliye",
                subcategory="Ev Taşıma",
                location="Kadıköy, Moda",
                available_dates=["2026-07-30"],
                status=Job.Status.CANCELLED,
            )

        # 10. Open job whose dates overlap job5 — lets anyone log in as testusta
        # and see the schedule-conflict block live, without extra setup.
        if aysemusteri3:
            Job.objects.create(
                customer=aysemusteri3,
                title="Ev genel elektrik kontrolü",
                description="Eve yeni taşındık, genel elektrik tesisatının kontrol edilmesini istiyoruz.",
                category="elektrik",
                subcategory="Kablo & Tesisat",
                location="Şişli, Mecidiyeköy",
                available_dates=["2026-07-20", "2026-07-22"],
                status=Job.Status.OPEN,
            )
