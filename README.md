# Engineering Harness v0.1

Küçük ekipler için ürün odaklı, correctness-first, risk-adaptive agent çalışma sistemi.
Dot, LangGraph, Redis, RabbitMQ, ayrı orchestration backend veya Docker gerektirmez.
Python 3.10+ ve Git yeterli; ürünün normal araçları ayrıca gerekir.

## Kurulum (önce deneme reposunda)

Harness reposunu klonla veya kaynak arşivini aç. Ürün reposunun kökünde:

    python /path/to/engineering-harness/harness.py install --project . --runtime codex

Claude Code kullanıyorsan `--runtime claude`, ikisini kullanıyorsan `--runtime both`.
Windows'ta `python` yerine gerekirse `py -3` kullan.
Kurulum mevcut AGENTS.md/CLAUDE.md içine yalnızca işaretli kısa bir blok ekler;
mevcut hook ayarlarını kaybetmeden birleştirir ve çakışan dosyaları değiştirmez.
Hook'ları güvenilir proje olarak gözden geçirip etkinleştir. Codex/Claude sürümünün
hook olaylarını desteklediğini doğrula. İlk denemede gerçek prod verisi/secrets verme.

    python .harness/harness.py status
    python .harness/harness.py task start --id DEMO-01 --scope S3 --risk R3 --title "Grup dersi rezervasyonu" --phase discovery
    python .harness/harness.py task phase --phase prototype
    python .harness/harness.py task phase --phase waiting-product

Ürün onayını gerçekten verdikten sonra agent bunu karar kaydına geçirir:

    python .harness/harness.py checkpoint --kind product --note "User approved prototype v1 in chat"
    python .harness/harness.py task phase --phase implementation
    python .harness/harness.py run --kind build -- dotnet build
    python .harness/harness.py run --kind integration -- dotnet test
    python .harness/harness.py verify
    python .harness/harness.py task complete

Komutları normalde agent çalıştırır. `run` komutunda ürünün mevcut gerçek build/test
komutlarını kullan. Çalıştırılan komutun exit code'u ve kaynak fingerprint'i kayıt altına
alınır. Sadece başarılı komut testin anlamlı olduğunu kanıtlamaz; reviewer ayrıca
testin gerçekten çalıştığını ve ilgili davranışı doğruladığını inceler.

## Nasıl çalışır?

- Tek kısa yönlendirme, ihtiyaç oldukça açılan [WORKFLOW.md](WORKFLOW.md).
- Ürün keşfi; gerekirse 45 soru, teknik isimler konusunda insanı meşgul etme.
- Etkileşimli prototip → ürün onayı → teknik tasarım → spec güncelleme → ticket → implementasyon.
- Rutin görevlerde keşif, prototip, ticket ve review aşamaları orantılı olarak atlanabilir.
- Test sayısı hedefi yok. Mevcut testleri kullan, gerçek riskleri doğrula.
- Stop hook eksik güncel kanıtta devam ister; tekrar sınırı vardır, tamamlandı diye işaretlemez.
- PreCompact kayıtlı görev ve kararları snapshot'a yazar. PostCompact hatırlatma gösterir.
  Hook kendi başına konuşmayı semantik olarak anlayamaz; agent önemli kararı **anında**
  kaydetmelidir. SessionStart/UserPromptSubmit da recovery bağlamını yükler.
- SessionStart/End, UserPromptSubmit, SubagentStart/Stop, PostToolUse olayları local log.
  Prompt varsayılan olarak hash + uzunluk; ham prompt taşımak için config'de açık tercih
  gerekir, redaksiyon garanti değildir. Token sayısı ancak runtime gönderirse ölçülür.
- Ürün kuralları ürün reposunda; harness yalnızca süreç ve şablonları içerir.

## Güvenlik sınırı

Hook'lar iyi niyetli agent için koruyucu mekanizmadır, güvenlik sandbox'ı değildir.
Shell komut analizi dolaylı scriptleri, tüm MCP araçlarını ve tüm platformları
kapsayamaz. Prod credential'larını agent'a hiç verme; staging ayrı test DB ve
sentetik/anonymize veriyle çalışsın. CI/release koruması dışarıda uygulanmalı.
Harness hiçbir prod deployment çalıştırmaz; `release-check` sadece hazırlığı raporlar.
Private repo dahi gerçek secret, müşteri verisi, log veya prompt arşivi içermez.

## Dış skill'ler

[UPSTREAM.md](UPSTREAM.md) doğrulanmış/adaptasyon hedefi kaynak listesidir.
Bu sürüm yerel bağımsız akışı içerir; üçüncü taraf skill'leri otomatik indirip
çalıştırmaz. İncelenmiş ve sürümü sabitlenmiş dış skill'leri gerektiğinde kullan.
Bu repo, üçüncü taraf projelerin kendisi değildir.

## Test ve durum

    python -m unittest discover -s tests -v

Yerel script testleri; gerçek Codex ve Claude canlı hook uçtan uca testi ilk pilot
üründe yapılacak. Test raporu ile runtime uyumluluğunu karıştırma.

## Pilot notları

- `--require build --require concurrency` gibi kategorileri task başında sadece
  gerçekten gerekliyse ekle. R2–R4 için varsayılan en az bir test kategorisi istenir;
  R0–R1 için süreç talimatı davranışa uygun kontrol seçtirir.
- S3 için anlamlı yeni UX belirsizse `--approval-required` kullan; S4 bunu otomatik ister.
  Checkpoint'i yazmak tek başına insan onayının doğruluğunu kanıtlamaz.
- `run` komutu raw test çıktısını ekrana verir, kalıcı yerel kanıtta komut, çıkış
  kodu, süre, çıktı SHA256 ve kaynak fingerprint'i saklar. Exit 0 tek başına
  anlamlı test demek değildir. Testte hiç vaka çalışmadıysa tamamlandı sayma.
- Hook'lar mutlak güvenlik değildir. Varsayılan olarak doğrudan git push da
  engellenir; kullanıcı kendisi push edebilir. UI/CI izinlerini ayrıca düzenle.
- Hook konfigürasyonu makineye özel interpreter ve dosya yolu kullanır.
  Farklı makinelerde installer'ı yeniden çalıştır; aynı repo içindeki diğer hook
  ayarlarını korur. Windows ve farklı shell'lerde pilot şart.
- Her repo için tek aktif task state'i var; paralel implementer'lar ayrı worktree/
  yerel state kullanmalı. Task ve spec dosyaları kalıcı proje dokümanlarıdır.
- Ham prompt kaydı varsayılan kapalı: hash ve uzunluk, task başlığı, seans olayları
  tutulur; kişisel veri riski yüzünden bilinçli karar vermeden açma. Policy'de
  açılırsa yalnızca yerel, kısmi redaksiyonlu metin yazılır; redaksiyon tam güvence değildir.
- Claude PostCompact systemMessage'ı görmezden gelir; v0.1 PostCompact snapshot yazar,
  Claude PreCompact özet talimatı ve SessionStart/UserPromptSubmit geri yüklemesi
  kullanılır. Codex PostCompact systemMessage görüntüleme davranışı pilotlanmalıdır.
- Kullanıcı onayı, token sayımı, review süresi ve production'a kaçan hatalar
  otomatik uydurulmaz; ölçülemeyen alanlar null. Retro checkpoint ile kaydedilebilir.
