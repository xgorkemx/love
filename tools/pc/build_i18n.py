#!/usr/bin/env python3
"""Writes pc/assets/i18n/ui.csv (keys, en, tr) from the table below.

The key of a line is its English text, exactly as the code has it, so labels
and buttons are translated by Godot without a change in the code (their text
is looked up when drawn); texts with a value in them go through UI.t().
Run:  python3 tools/pc/build_i18n.py   then   godot --headless --path pc --import
"""
import csv, os

T = {
    # ---- common
    "OK": "Tamam", "Close": "Kapat", "Cancel": "İptal", "Confirm": "Onayla", "Yes": "Evet", "No": "Hayır",
    "Back": "Geri", "Exit": "Çıkış", "Start": "Başlat", "Settings": "Ayarlar", "Empty": "Boş", "Gold": "Altın",
    "Delete": "Sil", "Create": "Oluştur", "Random": "Rastgele", "Search": "Ara", "Accept": "Kabul et", "Decline": "Reddet",
    "Language": "Dil",
    # ---- launcher, sign-in, characters
    "Announcements": "Duyurular", "ANNOUNCEMENTS": "DUYURULAR", "News": "Haberler", "Links": "Bağlantılar",
    "Graphics and window settings apply when the game starts.\nKeys and more options: in the game, Esc → Settings.":
        "Grafik ve pencere ayarları oyun açılırken uygulanır.\nTuşlar ve diğer seçenekler: oyunda Esc → Ayarlar.",
    "Start the game (Enter)": "Oyunu başlat (Enter)",
    "Press any key": "Bir tuşa bas", "Sign in": "Giriş yap", "Account ID": "Hesap adı", "Password": "Şifre", "Server": "Sunucu",
    "Remember account ID": "Hesap adını hatırla", "Login": "Giriş", "Contacting gateway…": "Sunucuya ulaşılıyor…",
    "Connecting to %s…": "%s sunucusuna bağlanılıyor…",
    "Choose a realm": "Bir diyar seç", "Signed in as %s": "%s olarak giriş yapıldı", "Connect": "Bağlan",
    "Multiplayer server": "Çok oyunculu sunucu", "IP or host (empty = play alone)": "IP veya adres (boş = tek başına oyna)",
    "Server account": "Sunucu hesabı", "Account ID on this server": "Bu sunucudaki hesap adı", "Create account": "Hesap oluştur",
    "Creating the account…": "Hesap oluşturuluyor…",
    "No characters yet": "Henüz karakter yok",
    "Create your first traveller to begin the journey along the Silk Road.": "İpek Yolu yolculuğuna başlamak için ilk yolcunu oluştur.",
    "Level %d %s": "Seviye %d %s", "Location: %s": "Konum: %s",
    "+ Create": "+ Oluştur", "Enter World": "Dünyaya gir", "Change Realm": "Diyar değiştir", "Logout": "Oturumu kapat",
    "Delete %s?": "%s silinsin mi?",
    "Type the character's name to confirm. This cannot be undone.": "Onaylamak için karakterin adını yaz. Bu geri alınamaz.",
    "Create a traveller": "Yolcu oluştur", "Character name": "Karakter adı",
    "Drag to turn the character": "Karakteri çevirmek için sürükle",
    "Lost the connection to the server.": "Sunucu bağlantısı koptu.", "Creating on the server…": "Sunucuda oluşturuluyor…",
    "Loading…": "Yükleniyor…", "Entering the world…": "Dünyaya giriliyor…", "Realm: %s": "Diyar: %s",
    # ---- the game menu and prompts
    "Menu": "Menü", "Resume": "Devam et", "Character Select": "Karakter seçimi", "Quit Game": "Oyundan çık",
    "[%s] Teleport — %s": "[%s] Işınlan — %s", "[G] Talk to %s": "[G] %s ile konuş",
    # ---- settings
    "Audio": "Ses", "Video": "Görüntü", "Controls": "Kontroller",
    "Master volume": "Ana ses", "Music": "Müzik", "Effects": "Efektler", "Ambience": "Ortam",
    "Graphics quality": "Grafik kalitesi", "Low": "Düşük", "Medium": "Orta", "High": "Yüksek", "Ultra": "Ultra",
    "Low: older or laptop PCs.  Medium: balanced.  High: full quality.\nUltra: strong graphics cards (global illumination, volumetric fog, HDR bloom, TAA).":
        "Düşük: eski veya dizüstü bilgisayarlar.  Orta: dengeli.  Yüksek: tam kalite.\nUltra: güçlü ekran kartları (küresel aydınlatma, hacimli sis, HDR parlama, TAA).",
    "Depth of field (Ultra)": "Alan derinliği (Ultra)", "Graphics quality: %s.": "Grafik kalitesi: %s.",
    "Window": "Pencere", "Windowed": "Pencereli", "Borderless": "Kenarlıksız", "Fullscreen": "Tam ekran",
    "Resolution (windowed)": "Çözünürlük (pencereli)", "Vertical sync": "Dikey eşitleme", "Show FPS counter": "FPS sayacını göster",
    "Interface size": "Arayüz boyutu",
    "Size of the text, windows and HUD (the 3D view is not changed).": "Yazıların, pencerelerin ve arayüzün boyutu (3B görüntü değişmez).",
    "Interface size: %d %%.": "Arayüz boyutu: %%%d.",
    "Language of the menus and windows. Item, skill and quest names stay in English.":
        "Menülerin ve pencerelerin dili. Eşya, yetenek ve görev adları İngilizce kalır.",
    "Language: %s. Some texts change when the game is next started.": "Dil: %s. Bazı yazılar oyun yeniden açılınca değişir.",
    "Window places": "Pencere yerleri", "Reset": "Sıfırla",
    "Windows open where you left them. Reset: back to their first places.":
        "Pencereler bıraktığın yerde açılır. Sıfırla: ilk yerlerine döner.",
    "Window places forgotten.": "Pencere yerleri sıfırlandı.",
    "Click a key, then press the new one (Esc cancels). A key used by another action is swapped. Hotbar 1-0, Enter (chat) and Esc stay fixed.":
        "Bir tuşa tıkla, sonra yenisine bas (Esc iptal eder). Başka bir işlemde kullanılan tuş yer değiştirir. Yetenek çubuğu 1-0, Enter (sohbet) ve Esc sabittir.",
    "Press a key…": "Bir tuşa bas…", "Press the new key for \"%s\".": "\"%s\" için yeni tuşa bas.",
    "Reset to defaults": "Varsayılanlara dön", "Keys reset to the defaults.": "Tuşlar varsayılana döndü.",
    "Cancelled.": "İptal edildi.", "%s is reserved (chat / hotbar).": "%s ayrılmış bir tuş (sohbet / yetenek çubuğu).", "%s bound.": "%s atandı.",
    # ---- chat and the menu buttons
    "All": "Tümü", "Local": "Yerel", "System": "Sistem", "Combat": "Savaş", "Skill Points": "Yetenek Puanı", "MENU": "MENÜ",
    "Character (C)": "Karakter (C)", "Skills (S)": "Yetenekler (S)", "Inventory (I)": "Envanter (I)",
    "World map (M)": "Dünya haritası (M)", "System menu (Esc)": "Sistem menüsü (Esc)",
    "Enter: type a message   /help: commands": "Enter: mesaj yaz   /help: komutlar",
    # ---- inventory, character
    "Inventory": "Envanter", "Page %d": "Sayfa %d", "Sort": "Sırala", "Alchemy": "Simya", "Avatar": "Avatar",
    "Sort all bag pages: equipment by slot and level, then\nAvatar items, potions and the rest; merges partial stacks.":
        "Tüm çanta sayfalarını sıralar: önce yuvaya ve seviyeye göre ekipman,\nsonra Avatar eşyaları, iksirler ve diğerleri; yarım yığınları birleştirir.",
    "Open the alchemy window (K): enhance equipment with elixirs\nand add magic or attribute stones.":
        "Simya penceresini açar (K): ekipmanı iksirlerle güçlendir,\nbüyü veya nitelik taşları ekle.",
    "Nothing worn in this slot: every stat is a gain.": "Bu yuvada bir şey yok: her değer kazançtır.", "Same stats.": "Değerler aynı.",
    "Character": "Karakter", "Drag to move. C closes the window.": "Taşımak için sürükle. C pencereyi kapatır.",
    "Drag to turn the character.": "Karakteri çevirmek için sürükle.",
    "Equipment changes in the Inventory (I)": "Ekipman Envanterden (I) değiştirilir", "Distribute now": "Şimdi dağıt",
    "Points stay free: spend them with (+).": "Puanlar serbest kalır: (+) ile harca.",
    "Choose an automatic mode first.": "Önce bir otomatik mod seç.",
    # ---- shops, mall, teleport
    "Buy": "Satın al", "Buy back": "Geri al", "Qty": "Adet", "Buy ×%d": "Satın al ×%d", "%s gold": "%s altın",
    "Double-click to buy. Sell: right-click a bag item or drag it here.":
        "Satın almak için çift tıkla. Satmak için çantadaki eşyaya sağ tıkla veya buraya sürükle.",
    "Buy back for %s gold": "%s altına geri al", "You can buy it, but not wear it yet.": "Satın alabilirsin ama henüz giyemezsin.",
    "Enter Item Mall": "Item Mall'a gir",
    "The world does not stop while the Item Mall is open:\nmonsters and other players can still attack you.\nIt is safest to use it inside a city.":
        "Item Mall açıkken dünya durmaz:\ncanavarlar ve diğer oyuncular sana saldırabilir.\nEn güvenlisi şehir içinde kullanmaktır.",
    "Write item name": "Eşya adını yaz", "Original": "Orijinal", "Buying list": "Alım listesi", "Obtained list": "Alınanlar",
    "No items yet.": "Henüz eşya yok.", "You have not bought any item yet.": "Henüz hiç eşya almadın.", "No purchases yet.": "Henüz alım yok.",
    "Take off all": "Hepsini çıkar", "Take off": "Çıkar", "Wear": "Giy",
    "Teleporter": "Işınlayıcı", "DESTINATION": "VARIŞ YERİ", "Travel fee": "Yolculuk ücreti", "Your gold": "Altının",
    "Teleporter of %s": "%s Işınlayıcısı",
    "This teleporter has no destination.": "Bu ışınlayıcının varış yeri yok.",
    "Stand by the teleporter to travel.": "Yolculuk için ışınlayıcının yanında dur.",
    "Not enough gold: you need %s more.": "Yeterli altın yok: %s daha gerekiyor.",
    "Gate of the Jade Frontier": "Yeşim Sınırının Kapısı", "City of the Golden Horn": "Altın Boynuz Şehri",
    # ---- skills
    "ADD": "EKLE", "SKILLS  ·  MASTERY": "YETENEKLER  ·  USTALIK",
    "S: open / close   ·   drag skills to the bar": "S: aç / kapat   ·   yetenekleri çubuğa sürükle",
    "Change Build": "Build değiştir", "Weapon": "Silah", "Raise mastery": "Ustalığı yükselt", "Select a skill": "Bir yetenek seç",
    "Learn Skill": "Yeteneği öğren", "Upgrade Skill": "Yeteneği geliştir", "Choose your Build": "Build'ini seç",
    "Changing the build resets every mastery and skill; all skill points you spent are refunded.":
        "Build değiştirmek tüm ustalık ve yetenekleri sıfırlar; harcadığın yetenek puanları geri verilir.",
    "Current build": "Şu anki build", "Change build to %s?": "Build %s olarak değişsin mi?",
    "All masteries and skills will be reset and the spent skill points refunded.":
        "Tüm ustalık ve yetenekler sıfırlanır, harcanan yetenek puanları geri verilir.",
    "Skill bar page (F1-F5, or ` for the next)": "Yetenek çubuğu sayfası (F1-F5, sonraki için `)",
    "Experience %d / %d": "Deneyim %d / %d",
    # ---- quests, party, trade, pets, map
    "Quest Log": "Görev Günlüğü", "Objectives": "Hedefler", "Rewards": "Ödüller", "Complete": "Tamamla", "Abandon": "Bırak",
    "Hand in to %s.": "%s kişisine teslim et.", "Active (%d/%d)": "Etkin (%d/%d)", "Completed: %d / %d": "Tamamlanan: %d / %d",
    "Party": "Parti", "Party (%d/%d)": "Parti (%d/%d)", "Loot": "Ganimet", "Round robin (shared in turn)": "Sırayla (dönüşümlü paylaşım)",
    "Free for all (killer's drops)": "Serbest (öldüren alır)", "Leave party": "Partiden ayrıl", "Invite": "Davet et",
    "Nearby players": "Yakındaki oyuncular", "Nobody within 40 m.": "40 m içinde kimse yok.",
    "Trade": "Takas", "Your offer": "Senin teklifin", "Set": "Ayarla", "Their offer": "Karşı teklif",
    "Your bag (click to offer)": "Çantan (teklif için tıkla)", "Lock offer": "Teklifi kilitle", "Confirm trade": "Takası onayla",
    "Trade with %s": "%s ile takas",
    "Click your bag items to offer them. Both lock, then both confirm.":
        "Teklif etmek için çantandaki eşyalara tıkla. İki taraf kilitler, sonra iki taraf onaylar.",
    "Confirmed": "Onaylandı", "Unlock": "Kilidi aç",
    "Pet": "Evcil hayvan", "Send back": "Geri gönder", "Storage": "Depo", "Take All": "Hepsini al", "Auto Sort": "Otomatik sırala",
    "Pickup": "Toplama", "Pick up": "Topla", "Grade": "Kalite", "Kind": "Tür", "Monster materials": "Canavar malzemeleri",
    "Potions and other items": "İksirler ve diğer eşyalar", "Double- or right-click: to your inventory": "Çift veya sağ tık: envanterine",
    "Centre on me": "Beni ortala", "Monsters": "Canavarlar", "Close (M)": "Kapat (M)",
}

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pc", "assets", "i18n", "ui.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["keys", "en", "tr"])
    for k in T:
        w.writerow([k, k, T[k]])
print(len(T), "lines ->", os.path.normpath(out))
