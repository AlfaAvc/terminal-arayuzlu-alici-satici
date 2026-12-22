"""İkinci el elektronik ürün kataloğu ve deterministik kusur atama modülü."""

from __future__ import annotations

import random
from typing import Any, Optional

from models import Defect, DefectSeverity, Product, ProductCategory

_UNSET = object()

_PRODUCT_TEMPLATES: tuple[Product, ...] = (
    Product(
        id="smartphone_pro14",
        name="ProPhone 14 Pro 256GB",
        category=ProductCategory.SMARTPHONE,
        specs=('6.1" LTPO Super Retina 120Hz OLED Ekran', "256GB NVMe Depolama", "48MP Üçlü Pro Kamera Sistemi (OIS)", "A16 Pro İşlemci / 5G Desteği", "Kutu ve Orijinal USB-C Kablosu Dahil"),
        condition="Çok İyi (İkinci El)",
        initial_price=26000, seller_min_price=19500, buyer_max_budget=26500, buyer_target_price=21500, icon_key="smartphone",
        possible_defects=(
            Defect("smartphone_battery_low", "Pil Sağlığı Düşük (%76)", "Pil sağlığı %76 seviyesine gerilemiş ve yoğun kullanımda gün ortasında yeniden şarj gerektiriyor; pil değişimi önerilir.", DefectSeverity.LOW, 0.12, "Pil ayarları menüsünde servis/bakım uyarısı gözlemleniyor."),
            Defect("smartphone_screen_micro_scratch", "Ekranda Mikro Çizikler", "Ekran camının üst bölgesinde ışık altında belirginleşen çoklu mikro çizikler ve oleofobik kaplama aşınması mevcut.", DefectSeverity.MEDIUM, 0.14, "Ekran ışığa tutulduğunda yüzeyde ince yansıma izleri görülüyor."),
            Defect("smartphone_camera_ois_fault", "Kamera OIS Odaklama Arızası", "Ana kamerada optik görüntü sabitleyici (OIS) titreşim yapıyor ve düşük ışıkta odaklama gecikmesi yaşanıyor.", DefectSeverity.MEDIUM, 0.17, "Kamera açıldığında hafif mekanik tıkırtı ve odak dalgalanması var."),
            Defect("smartphone_charging_port_loose", "Şarj Soketinde Gevşeklik", "Şarj portu girişi gevşemiş; kablo hafif hareket ettirildiğinde bağlantı kesiliyor ve hızlı şarj kararsız çalışıyor.", DefectSeverity.HIGH, 0.22, "Şarj kablosu takıldığında sokette belirgin boşluk hissediliyor."),
        ),
    ),
    Product(
        id="laptop_ultrabook",
        name="UltraBook X15 RTX 4060",
        category=ProductCategory.LAPTOP,
        specs=('15.6" QHD 165Hz IPS Ekran', "Intel Core i7-13700H / RTX 4060 8GB GPU", "16GB DDR5 RAM / 1TB PCIe 4.0 SSD", "Alüminyum Kasa / Aydınlatmalı Klavye", "Orijinal 180W Güç Adaptörü Dahil"),
        condition="İyi (İkinci El)",
        initial_price=38000, seller_min_price=29000, buyer_max_budget=38500, buyer_target_price=32000, icon_key="laptop",
        possible_defects=(
            Defect("laptop_battery_wear", "Batarya Kapasite Kaybı", "Batarya tasarım kapasitesinin %71'ine düşmüş durumda; prizden çıkarıldığında pil süresi 2 saatin altına iniyor.", DefectSeverity.LOW, 0.11, "Güç göstergesi tam doluyken bile kalan süreyi kısa tahmin ediyor."),
            Defect("laptop_hinge_backlight_bleed", "Menteşe Gevşekliği ve Işık Sızması", "Ekran menteşeleri gevşemiş ve koyu sahnelerde alt çerçeve kenarından belirgin arka ışık sızması görülüyor.", DefectSeverity.MEDIUM, 0.15, "Kapak açılıp kapanırken menteşede hafif esneme fark ediliyor."),
            Defect("laptop_port_keyboard_fault", "USB-C Portu ve Tuş Tepki Sorunu", "Sol taraftaki Thunderbolt/USB-C portu veri aktarımı yapmıyor ve klavyedeki birkaç tuş sert basılmadan algılanmıyor.", DefectSeverity.MEDIUM, 0.19, "Yan portlardan birinde bağlantı ışığı tepki vermiyor."),
            Defect("laptop_thermal_throttling", "Yüksek Yükte Termal Kısma / Fan Arızası", "Sağ soğutma fanı yüksek devirde sürtünme sesi çıkarıyor ve GPU yük altında 95°C'yi aşarak frekans düşürüyor.", DefectSeverity.HIGH, 0.21, "Boşta bile kasa sağ altından alışılmadık fan uğultusu geliyor."),
        ),
    ),
    Product(
        id="headphones_anc",
        name="AirSound Studio ANC Pro",
        category=ProductCategory.WIRELESS_HEADPHONES,
        specs=("Hibrit Aktif Gürültü Engelleme (ANC)", "40mm Özel Neodimyum Ses Sürücüleri", "Bluetooth 5.3 ve Çoklu Cihaz Bağlantısı", "35 Saat Pil Ömrü / USB-C Hızlı Şarj", "Sert Taşıma Kılıfı ve 3.5mm Kablo Dahil"),
        condition="Temiz (İkinci El)",
        initial_price=7500, seller_min_price=5200, buyer_max_budget=7600, buyer_target_price=6000, icon_key="wireless_headphones",
        possible_defects=(
            Defect("headphones_earpad_wear", "Kulak Pedlerinde Soyulma", "Her iki kulak pedinin suni deri kaplamasında dökülme ve sünger kısmında sertleşme var; hijyen ve konfor için değişim gerekir.", DefectSeverity.LOW, 0.12, "Kulak yastıklarının iç kenarlarında yüzey çatlakları seçiliyor."),
            Defect("headphones_mic_bluetooth_drop", "Mikrofon Cızırtısı ve Kopma", "Görüşme sırasında dahili mikrofon ortam gürültüsünü filtreleyemiyor ve Bluetooth bağlantısı 4-5 metrede kesintiye uğruyor.", DefectSeverity.MEDIUM, 0.16, "Eşleştirme sırasında ses bağlantısı kısa süreli duraksıyor."),
            Defect("headphones_driver_imbalance", "Sağ Sürücüde Ses Dengesizliği", "Sağ kulaklık sürücüsü sol tarafa göre yaklaşık %25 daha düşük ses veriyor ve yüksek seste bas frekanslarda titreme yapıyor.", DefectSeverity.MEDIUM, 0.20, "Müzik çalarken stereo dengesi hafifçe sola kayıyor gibi duyuluyor."),
            Defect("headphones_anc_sensor_fault", "ANC Modunda Sürekli Uğultu Arızası", "Aktif gürültü engelleme açıldığında sol kapsüldeki geri besleme mikrofonu arızalı olduğu için sürekli rüzgar/uğultu sesi üretiyor.", DefectSeverity.HIGH, 0.24, "ANC düğmesine basıldığında sol taraftan hafif statik ses duyuluyor."),
        ),
    ),
    Product(
        id="console_ps5",
        name="PlayStation 5 Slim 1TB",
        category=ProductCategory.GAME_CONSOLE,
        specs=("1TB Yüksek Hızlı Özel NVMe SSD", "4K 120Hz HDMI 2.1 Video Çıkışı", "1x DualSense Kablosuz Kontrolcü", "Ultra HD Blu-ray Disk Sürücüsü", "Güç, HDMI 2.1 ve USB-C Kabloları Dahil"),
        condition="Çok İyi (İkinci El)",
        initial_price=22000, seller_min_price=16500, buyer_max_budget=22500, buyer_target_price=18500, icon_key="game_console",
        possible_defects=(
            Defect("console_cosmetic_thumbstick_wear", "Kasa Çizikleri ve Analog Aşınması", "Parlak orta panelde kılcal çizikler ve DualSense kontrolcünün sol analog lastiğinde belirgin yüzey aşınması bulunuyor.", DefectSeverity.LOW, 0.12, "Kontrolcü analog başlığında ve parlak şeritte kullanım izi var."),
            Defect("console_controller_drift", "DualSense Analog Stick Drift", "DualSense kontrolcünün sol analog kolu merkez konumdayken menülerde ve oyunlarda sola doğru istenmeyen kayma yapıyor.", DefectSeverity.MEDIUM, 0.16, "Ana menüde imleç dokunulmadığında bile ara sıra hareket ediyor."),
            Defect("console_disc_drive_slow", "Optik Disk Sürücüsü Okuma Gecikmesi", "Blu-ray disk sürücüsü oyun disklerini takarken yüksek mekanik ses çıkarıyor ve kurulum sırasında birkaç kez okuma hatası veriyor.", DefectSeverity.MEDIUM, 0.20, "Disk yuvası çevresinde hafif mekanik çalışma sesi dikkat çekiyor."),
            Defect("console_hdmi_port_loose", "HDMI Portunda Temassızlık Arızası", "Arka HDMI 2.1 portunun iç pinlerinde gevşeme var; kablo hafifçe oynadığında 4K görüntü sinyali tamamen kesiliyor.", DefectSeverity.HIGH, 0.22, "Arka HDMI girişi çevresinde hafif fiziksel zorlanma izi görülüyor."),
        ),
    ),
)

_PRODUCT_BY_ID = {p.id: p for p in _PRODUCT_TEMPLATES}


def get_product_catalog() -> list[Product]:
    """Katalogdaki tüm ürün şablonlarının temiz kopyalarını döndürür."""
    return [p.clone_with_defect(None) for p in _PRODUCT_TEMPLATES]


def get_product_template(product_id: str) -> Product:
    """ID'ye göre ürün şablonu döndürür."""
    template = _PRODUCT_BY_ID.get(product_id)
    if template is None:
        raise ValueError(f"Bilinmeyen ürün ID: {product_id!r}")
    return template.clone_with_defect(template.actual_defect)


def create_product_instance(
    product_id: str,
    seed: Optional[int] = None,
    defect_probability: float = 0.65,
    forced_defect: Any = _UNSET,
) -> Product:
    """Oyun başında sabitlenen kusurla birlikte bir ürün örneği üretir."""
    template = get_product_template(product_id)

    if forced_defect is _UNSET:
        rng = random.Random(seed)
        prob = max(0.0, min(1.0, float(defect_probability)))
        defect = rng.choice(template.possible_defects) if (template.possible_defects and rng.random() < prob) else None
    elif forced_defect is None or isinstance(forced_defect, Defect):
        defect = forced_defect
    elif isinstance(forced_defect, str):
        defect = next((d for d in template.possible_defects if d.code == forced_defect), None)
        if defect is None:
            raise ValueError(f"{product_id!r} ürünü için geçersiz kusur kodu: {forced_defect!r}")
    else:
        raise TypeError("forced_defect yalnızca _UNSET, None, Defect veya kusur kodu (str) olabilir.")

    return template.clone_with_defect(defect)
