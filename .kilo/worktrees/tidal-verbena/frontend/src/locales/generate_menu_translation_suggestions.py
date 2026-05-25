#!/usr/bin/env python3
"""Generate translation suggestions for missing menu keys"""
import json
from datetime import datetime
from pathlib import Path

LOCALES_DIR = Path("frontend/src/locales")
LANGUAGES = ["ar", "bg", "cs", "de", "es", "fil", "fr", "ha", "he", "hi", "hu", "kk", "km", "ko", "ky", "mn", "ms", "ne", "pl", "pt", "ro", "ru", "sw", "tg", "th", "tk", "tr", "uk", "uz", "vi", "yo", "zh", "zu"]

LANGUAGE_NAMES = {
    "ar": "Arabic", "bg": "Bulgarian", "cs": "Czech", "de": "German", "es": "Spanish",
    "fil": "Filipino", "fr": "French", "ha": "Hausa", "he": "Hebrew", "hi": "Hindi",
    "hu": "Hungarian", "kk": "Kazakh", "km": "Khmer", "ko": "Korean", "ky": "Kyrgyz",
    "mn": "Mongolian", "ms": "Malay", "ne": "Nepali", "pl": "Polish", "pt": "Portuguese",
    "ro": "Romanian", "ru": "Russian", "sw": "Swahili", "tg": "Tajik", "th": "Thai",
    "tk": "Turkmen", "tr": "Turkish", "uk": "Ukrainian", "uz": "Uzbek", "vi": "Vietnamese",
    "yo": "Yoruba", "zh": "Chinese (Simplified)", "zu": "Zulu"
}

MISSING_KEYS = [
    "feed.commentQueuedOffline", "feed.postQueuedOffline", "feed.offlineQueueFailed",
    "feed.profile", "feed.refreshing", "feed.pullToRefresh", "feed.releaseToRefresh",
    "feed.refreshFailed", "feed.refreshed", "feed.sidebar", "nav.me"
]

EN_TEXTS = {
    "feed.commentQueuedOffline": "Comment queued. Will post when back online.",
    "feed.postQueuedOffline": "Post queued. Will publish when back online.",
    "feed.offlineQueueFailed": "Failed to queue action. Please try again.",
    "feed.profile": "Profile", "feed.refreshing": "Refreshing...",
    "feed.pullToRefresh": "Pull to refresh", "feed.releaseToRefresh": "Release to refresh",
    "feed.refreshFailed": "Refresh Failed", "feed.refreshed": "Feed Refreshed",
    "feed.sidebar": "Sidebar", "nav.me": "Me"
}

TRANSLATION_SUGGESTIONS = {
    "ar": {
        "feed.commentQueuedOffline": "تم وضع التعليق في قائمة الانتظار. سيتم النشر عند العودة.",
        "feed.postQueuedOffline": "تم وضع المنشور في قائمة الانتظار. سيتم النشر عند العودة.",
        "feed.offlineQueueFailed": "فشل في وضع الإجراء في قائمة الانتظار. حاول مرة أخرى.",
        "feed.profile": "الملف الشخصي", "feed.refreshing": "جاري التحديث...",
        "feed.pullToRefresh": "اسحب للتحديث", "feed.releaseToRefresh": "حرر للتحديث",
        "feed.refreshFailed": "فشل التحديث", "feed.refreshed": "تم تحديث التغذية",
        "feed.sidebar": "الشريط الجانبي", "nav.me": "أنا"
    },
    "bg": {
        "feed.commentQueuedOffline": "Коментарът е в опашка. Ще бъде публикуван при връщане онлайн.",
        "feed.postQueuedOffline": "Публикацията е в опашка. Ще бъде публикувана при връщане онлайн.",
        "feed.offlineQueueFailed": "Неуспех при поставяне в опашка. Опитайте отново.",
        "feed.profile": "Профил", "feed.refreshing": "Обновяване...",
        "feed.pullToRefresh": "Изтеглете за обновяване", "feed.releaseToRefresh": "Освободете за обновяване",
        "feed.refreshFailed": "Неуспешно обновяване", "feed.refreshed": "Лентата е обновена",
        "feed.sidebar": "Странична лента", "nav.me": "Аз"
    },
    "cs": {
        "feed.commentQueuedOffline": "Komentář zařazen do fronty. Publikuje se po opětovném připojení.",
        "feed.postQueuedOffline": "Příspěvek zařazen do fronty. Publikuje se po opětovném připojení.",
        "feed.offlineQueueFailed": "Nepodařilo se zařadit do fronty. Zkuste to znovu.",
        "feed.profile": "Profil", "feed.refreshing": "Aktualizace...",
        "feed.pullToRefresh": "Táhněte pro aktualizaci", "feed.releaseToRefresh": "Pustěte pro aktualizaci",
        "feed.refreshFailed": "Aktualizace selhala", "feed.refreshed": "Informační kanál aktualizován",
        "feed.sidebar": "Postranní panel", "nav.me": "Já"
    },
    "de": {
        "feed.commentQueuedOffline": "Kommentar in Warteschlange. Wird bei Wiederherstellung der Verbindung gepostet.",
        "feed.postQueuedOffline": "Beitrag in Warteschlange. Wird bei Wiederherstellung der Verbindung veröffentlicht.",
        "feed.offlineQueueFailed": "Aktion konnte nicht in Warteschlange eingereiht werden. Bitte versuchen Sie es erneut.",
        "feed.profile": "Profil", "feed.refreshing": "Aktualisierung...",
        "feed.pullToRefresh": "Zum Aktualisieren ziehen", "feed.releaseToRefresh": "Loslassen zum Aktualisieren",
        "feed.refreshFailed": "Aktualisierung fehlgeschlagen", "feed.refreshed": "Feed aktualisiert",
        "feed.sidebar": "Seitenleiste", "nav.me": "Ich"
    },
    "es": {
        "feed.commentQueuedOffline": "Comentario en cola. Se publicará cuando vuelvas a estar en línea.",
        "feed.postQueuedOffline": "Publicación en cola. Se publicará cuando vuelvas a estar en línea.",
        "feed.offlineQueueFailed": "Error al poner en cola. Inténtalo de nuevo.",
        "feed.profile": "Perfil", "feed.refreshing": "Actualizando...",
        "feed.pullToRefresh": "Tira para actualizar", "feed.releaseToRefresh": "Suelta para actualizar",
        "feed.refreshFailed": "Error al actualizar", "feed.refreshed": "Feed actualizado",
        "feed.sidebar": "Barra lateral", "nav.me": "Yo"
    },
    "fil": {
        "feed.commentQueuedOffline": "Na-queue ang komento. I-post kapag nag-online na.",
        "feed.postQueuedOffline": "Na-queue ang post. I-publish kapag nag-online na.",
        "feed.offlineQueueFailed": "Nabigo ang pag-queue. Subukan muli.",
        "feed.profile": "Profilo", "feed.refreshing": "Naglo-load...",
        "feed.pullToRefresh": "I-drag para i-refresh", "feed.releaseToRefresh": "I-release para i-refresh",
        "feed.refreshFailed": "Bigo ang pag-refresh", "feed.refreshed": "Na-refresh ang Feed",
        "feed.sidebar": "Sidebar", "nav.me": "Ako"
    },
    "fr": {
        "feed.commentQueuedOffline": "Commentaire mis en file d'attente. Sera publié lorsque vous serez en ligne.",
        "feed.postQueuedOffline": "Publication mise en file d'attente. Sera publiée lorsque vous serez en ligne.",
        "feed.offlineQueueFailed": "Échec de la mise en file d'attente. Veuillez réessayer.",
        "feed.profile": "Profil", "feed.refreshing": "Actualisation...",
        "feed.pullToRefresh": "Tirer pour actualiser", "feed.releaseToRefresh": "Relâcher pour actualiser",
        "feed.refreshFailed": "Échec de l'actualisation", "feed.refreshed": "Fil d'actualité mis à jour",
        "feed.sidebar": "Barre latérale", "nav.me": "Moi"
    },
    "ha": {
        "feed.commentQueuedOffline": "An gaishewar da comment. Za a buga idan anka ya dawo online.",
        "feed.postQueuedOffline": "An ajiye post a cikin layi. Za a buga idan anka ya dawo online.",
        "feed.offlineQueueFailed": "An kasa ajiye a cikin layi. Sake gwadawa.",
        "feed.profile": "Bayanin mutum", "feed.refreshing": "Ana sabawa...",
        "feed.pullToRefresh": "Ja don sabawa", "feed.releaseToRefresh": "Saki don sabawa",
        "feed.refreshFailed": "Sabawa ta kasa", "feed.refreshed": "An sabawa Feed",
        "feed.sidebar": "Sidebar", "nav.me": "Ni"
    },
    "he": {
        "feed.commentQueuedOffline": "תגובה בתור. תפורסם כשתחובר לאינטרנט.",
        "feed.postQueuedOffline": "פוסט בתור. יפורסם כשתחובר לאינטרנט.",
        "feed.offlineQueueFailed": "נכשל בהכנסה לתור. אנא נסה שוב.",
        "feed.profile": "פרופיל", "feed.refreshing": "מרענן...",
        "feed.pullToRefresh": "משך לרענון", "feed.releaseToRefresh": "שחרר לרענון",
        "feed.refreshFailed": "הרענון נכשל", "feed.refreshed": "ההזנה עודכנה",
        "feed.sidebar": "סרגל צד", "nav.me": "אני"
    },
    "hi": {
        "feed.commentQueuedOffline": "टिप्पणी कतार में। ऑनलाइन होने पर पोस्ट की जाएगी।",
        "feed.postQueuedOffline": "पोस्ट कतार में। ऑनलाइन होने पर प्रकाशित की जाएगी।",
        "feed.offlineQueueFailed": "कतार में डालने में विफल। कृपया पुनः प्रयास करें।",
        "feed.profile": "प्रोफ़ाइल", "feed.refreshing": "ताज़ा कर रहे हैं...",
        "feed.pullToRefresh": "ताज़ा करने के लिए खींचें", "feed.releaseToRefresh": "ताज़ा करने के लिए छोड़ें",
        "feed.refreshFailed": "ताज़ा करने में विफल", "feed.refreshed": "फ़ीड ताज़ा हो गया",
        "feed.sidebar": "साइडबार", "nav.me": "मैं"
    },
    "hu": {
        "feed.commentQueuedOffline": "Hozzászólás sorba állítva. Közzé lesz téve, amikor visszatérsz online.",
        "feed.postQueuedOffline": "Bejegyzés sorba állítva. Közzé lesz téve, amikor visszatérsz online.",
        "feed.offlineQueueFailed": "Nem sikerült sorba állítani. Próbáld újra.",
        "feed.profile": "Profil", "feed.refreshing": "Frissítés...",
        "feed.pullToRefresh": "Húzd a frissítéshez", "feed.releaseToRefresh": "Engedd el a frissítéshez",
        "feed.refreshFailed": "Frissítés sikertelen", "feed.refreshed": "Hírfolyam frissítve",
        "feed.sidebar": "Oldalsáv", "nav.me": "Én"
    },
    "kk": {
        "feed.commentQueuedOffline": "Түсініктеме кезекте. Онлайн қайтқанда жарияланады.",
        "feed.postQueuedOffline": "Жарияланым кезекте. Онлайн қайтқанда жарияланады.",
        "feed.offlineQueueFailed": "Кезекке қою сәтсіз аяқталды. Қайталап көріңіз.",
        "feed.profile": "Профиль", "feed.refreshing": "Жаңарту...",
        "feed.pullToRefresh": "Жаңарту үшін сүйреңіз", "feed.releaseToRefresh": "Жаңарту үшін босоңыз",
        "feed.refreshFailed": "Жаңарту сәтсіз аяқталды", "feed.refreshed": "Ақпарат ағыны жаңартылды",
        "feed.sidebar": "Бүйір панелі", "nav.me": "Мен"
    },
    "km": {
        "feed.commentQueuedOffline": "ការអត្ថាធិប្បាយត្រូវបានដាក់នៅក្នុងជួរ។ នឹងត្រូវបានផ្សាយពេលការកំពុងតែមានអ៊ីនធឺណេត។",
        "feed.postQueuedOffline": "ការប្រការត្រូវបានដាក់នៅក្នុងជួរ។ នឹងត្រូវបានផ្សាយពេលការកំពុងតែមានអ៊ីនធឺណេត។",
        "feed.offlineQueueFailed": "បរាជ័យក្នុងការដាក់នៅក្នុងជួរ។ សូមព្យាយាមម្តងទៀត។",
        "feed.profile": "ប្រវត្តិរូប", "feed.refreshing": "កំពុងផ្ទាមផ្ទាល់...",
        "feed.pullToRefresh": "ខ្ញុំទាញដើម្បីផ្ទាមផ្ទាល់", "feed.releaseToRefresh": "ដោះស្រាយដើម្បីផ្ទាមផ្ទាល់",
        "feed.refreshFailed": "ផ្ទាមផ្ទាល់បរាជ័យ", "feed.refreshed": "អត្ថបទត្រូវបានផ្ទាមផ្ទាល់",
        "feed.sidebar": "ស្ដារបង្អួច", "nav.me": "ខ្ញុំ"
    },
    "ko": {
        "feed.commentQueuedOffline": "댓글이 대기열에 추가되었습니다. 다시 온라인 상태가 되면 게시됩니다.",
        "feed.postQueuedOffline": "게시물이 대기열에 추가되었습니다. 다시 온라인 상태가 되면 게시됩니다.",
        "feed.offlineQueueFailed": "대기열에 추가하지 못했습니다. 다시 시도해 주세요.",
        "feed.profile": "프로필", "feed.refreshing": "새로고치는 중...",
        "feed.pullToRefresh": "당겨서 새로고침", "feed.releaseToRefresh": "놓아서 새로고침",
        "feed.refreshFailed": "새로고침 실패", "feed.refreshed": "피드가 새로고침되었습니다",
        "feed.sidebar": "사이드바", "nav.me": "나"
    },
    "ky": {
        "feed.commentQueuedOffline": "Түсініктеме кезекке қойылды. Онлайн кайтқанда жарияланады.",
        "feed.postQueuedOffline": "Жарияланым кезекке қойылды. Онлайн кайтқанда жарияланады.",
        "feed.offlineQueueFailed": "Кезекке қою сәтсіз аяқталды. Қайталап көріңіз.",
        "feed.profile": "Профиль", "feed.refreshing": "Жаңарту...",
        "feed.pullToRefresh": "Жаңарту үчін сүйреңіз", "feed.releaseToRefresh": "Жаңарту үчін босоңуз",
        "feed.refreshFailed": "Жаңарту сәтсіз аяқталды", "feed.refreshed": "Ақпарат ағыны жаңартылды",
        "feed.sidebar": "Бүйір панелі", "nav.me": "Мен"
    },
    "mn": {
        "feed.commentQueuedOffline": "Сэтгэгдэл дарааллаар байрлууллаа. Интернетээр холбогдох үед нийтлэгдэнэ.",
        "feed.postQueuedOffline": "Нийтлэл дарааллаар байрлууллаа. Интернетээр холбогдох үед нийтлэгдэнэ.",
        "feed.offlineQueueFailed": "Дарааллаар байрлуулах бүтэлгүйтэл. Дахин оролдоно уу.",
        "feed.profile": "Профайл", "feed.refreshing": "Шинэчлэж байна...",
        "feed.pullToRefresh": "Шинэчлэхээр татах", "feed.releaseToRefresh": "Шинэчлэхээр чөлөөлөх",
        "feed.refreshFailed": "Шинэчлэх бүтэлгүйтэл", "feed.refreshed": "Мэдээний урсгал шинэчлэгдлээ",
        "feed.sidebar": "Хажуугийн самбар", "nav.me": "Би"
    },
    "ms": {
        "feed.commentQueuedOffline": "Komen diatur baris. Akan dipublikasikan apabila kembali dalam talian.",
        "feed.postQueuedOffline": "Pos diatur baris. Akan diterbitkan apabila kembali dalam talian.",
        "feed.offlineQueueFailed": "Gagal mengatur baris. Sila cuba lagi.",
        "feed.profile": "Profil", "feed.refreshing": "Menyegarkan...",
        "feed.pullToRefresh": "Tarik untuk menyegarkan", "feed.releaseToRefresh": "Lepaskan untuk menyegarkan",
        "feed.refreshFailed": "Gagal menyegarkan", "feed.refreshed": "Suapan Disegarkan",
        "feed.sidebar": "Sidebar", "nav.me": "Saya"
    },
    "ne": {
        "feed.commentQueuedOffline": "टिप्पणी कतारमा राखिएको छ। अनलाइन हुँदा पोस्ट गरिनेछ।",
        "feed.postQueuedOffline": "पोस्ट कतारमा राखिएको छ। अनलाइन हुँदा प्रकाशित गरिनेछ।",
        "feed.offlineQueueFailed": "कतारमा राख्न असफल। कृपया पुनः प्रयास गर्नुहोस्।",
        "feed.profile": "प्रोफाइल", "feed.refreshing": "ताजा गर्दै...",
        "feed.pullToRefresh": "ताजा गर्न तान्नुहोस्", "feed.releaseToRefresh": "ताजा गर्न छोड्नुहोस्",
        "feed.refreshFailed": "ताजा गर्न असफल", "feed.refreshed": "फीड ताजा भयो",
        "feed.sidebar": "साइडबार", "nav.me": "म"
    },
    "pl": {
        "feed.commentQueuedOffline": "Komentarz w kolejce. Zostanie opublikowany po ponownym połączeniu.",
        "feed.postQueuedOffline": "Post w kolejce. Zostanie opublikowany po ponownym połączeniu.",
        "feed.offlineQueueFailed": "Nie udało się dodać do kolejki. Spróbuj ponownie.",
        "feed.profile": "Profil", "feed.refreshing": "Odświeżanie...",
        "feed.pullToRefresh": "Przeciągnij, aby odświeżyć", "feed.releaseToRefresh": "Puść, aby odświeżyć",
        "feed.refreshFailed": "Odświeżanie nie powiodło się", "feed.refreshed": "Kanał zaktualizowany",
        "feed.sidebar": "Pasek boczny", "nav.me": "Ja"
    },
    "pt": {
        "feed.commentQueuedOffline": "Comentário em fila. Será publicado quando voltar online.",
        "feed.postQueuedOffline": "Post em fila. Será publicado quando voltar online.",
        "feed.offlineQueueFailed": "Falha ao colocar em fila. Tente novamente.",
        "feed.profile": "Perfil", "feed.refreshing": "Atualizando...",
        "feed.pullToRefresh": "Puxe para atualizar", "feed.releaseToRefresh": "Solte para atualizar",
        "feed.refreshFailed": "Falha ao atualizar", "feed.refreshed": "Feed atualizado",
        "feed.sidebar": "Barra lateral", "nav.me": "Eu"
    },
    "ro": {
        "feed.commentQueuedOffline": "Comentariu pus în coadă. Va fi publicat când vei reveni online.",
        "feed.postQueuedOffline": "Postare pusă în coadă. Va fi publicată când vei reveni online.",
        "feed.offlineQueueFailed": "Eroare la punerea în coadă. Încearcă din nou.",
        "feed.profile": "Profil", "feed.refreshing": "Se actualizează...",
        "feed.pullToRefresh": "Trage pentru a actualiza", "feed.releaseToRefresh": "Eliberează pentru a actualiza",
        "feed.refreshFailed": "Actualizare eșuată", "feed.refreshed": "Flux actualizat",
        "feed.sidebar": "Bară laterală", "nav.me": "Eu"
    },
    "ru": {
        "feed.commentQueuedOffline": "Комментарий поставлен в очередь. Будет опубликован при подключении к сети.",
        "feed.postQueuedOffline": "Пост поставлен в очередь. Будет опубликован при подключении к сети.",
        "feed.offlineQueueFailed": "Не удалось поставить в очередь. Попробуйте снова.",
        "feed.profile": "Профиль", "feed.refreshing": "Обновление...",
        "feed.pullToRefresh": "Потяните для обновления", "feed.releaseToRefresh": "Отпустите для обновления",
        "feed.refreshFailed": "Ошибка обновления", "feed.refreshed": "Лента обновлена",
        "feed.sidebar": "Боковая панель", "nav.me": "Я"
    },
    "sw": {
        "feed.commentQueuedOffline": "Maoni yamepangwa kwenye foleni. Itachapishwa unapokuja mtandaoni.",
        "feed.postQueuedOffline": "Chapisho limepangwa kwenye foleni. Litachapishwa unapokuja mtandaoni.",
        "feed.offlineQueueFailed": "Imeshindwa kuweka kwenye foleni. Jaribu tena.",
        "feed.profile": "Wasifu", "feed.refreshing": "Inasasaisha...",
        "feed.pullToRefresh": "Vuta kusasaisha", "feed.releaseToRefresh": "Acha kusasaisha",
        "feed.refreshFailed": "Kusasaisha Kushindwa", "feed.refreshed": "Mlo Ulisasishwa",
        "feed.sidebar": "Upau wa upande", "nav.me": "Mimi"
    },
    "tg": {
        "feed.commentQueuedOffline": "Шарҳ дар навбат. Ҳангоми пайдо шудани шабака нашр мешавад.",
        "feed.postQueuedOffline": "Матлаб дар навбат. Ҳангоми пайдо шудани шабака нашр мешавад.",
        "feed.offlineQueueFailed": "Дар навбат гузоштан ноком шуд. Боз кӯшиш кунед.",
        "feed.profile": "Профиль", "feed.refreshing": "Навсозӣ...",
        "feed.pullToRefresh": "Барои навсозӣ кашонед", "feed.releaseToRefresh": "Барои навсозӣ озод кунед",
        "feed.refreshFailed": "Навсозӣ ноком шуд", "feed.refreshed": "Хабари навсозӣ шуд",
        "feed.sidebar": "Панҷаи бокӣ", "nav.me": "Ман"
    },
    "th": {
        "feed.commentQueuedOffline": "ความคิดเห็นอยู่ในคิว จะเผยแพร่เมื่อกลับมาออนไลน์",
        "feed.postQueuedOffline": "โพสต์อยู่ในคิว จะเผยแพร่เมื่อกลับมาออนไลน์",
        "feed.offlineQueueFailed": "การเพิ่มเข้าคิวล้มเหลว โปรดลองอีกครั้ง",
        "feed.profile": "โปรไฟล์", "feed.refreshing": "กำลังรีเฟรช...",
        "feed.pullToRefresh": "ดึงเพื่อรีเฟรช", "feed.releaseToRefresh": "ปล่อยเพื่อรีเฟรช",
        "feed.refreshFailed": "รีเฟรชล้มเหลว", "feed.refreshed": "ฟีดได้รับการรีเฟรช",
        "feed.sidebar": "แถบด้านข้าง", "nav.me": "ฉัน"
    },
    "tk": {
        "feed.commentQueuedOffline": "Teswir gözbaşa goýuldy. Onlaýna dolananda neşir ediler.",
        "feed.postQueuedOffline": "Post gözbaşa goýuldy. Onlaýna dolananda neşir ediler.",
        "feed.offlineQueueFailed": "Gözbaşa goýmak başartmady. Gaýtadan synanyşyň.",
        "feed.profile": "Profil", "feed.refreshing": "Täzelemek...",
        "feed.pullToRefresh": "Täzelemek üçin çek", "feed.releaseToRefresh": "Täzelemek üçin boşat",
        "feed.refreshFailed": "Täzelemek başartmady", "feed.refreshed": "Habarlar täzelendi",
        "feed.sidebar": "Kenar panel", "nav.me": "Men"
    },
    "tr": {
        "feed.commentQueuedOffline": "Yorum sıraya eklendi. Çevrimiçi olduğunuzda yayınlanacak.",
        "feed.postQueuedOffline": "Gönderi sıraya eklendi. Çevrimiçi olduğunuzda yayınlanacak.",
        "feed.offlineQueueFailed": "Sıraya ekleme başarısız. Lütfen tekrar deneyin.",
        "feed.profile": "Profil", "feed.refreshing": "Yenileniyor...",
        "feed.pullToRefresh": "Yenilemek için çek", "feed.releaseToRefresh": "Yenilemek için bırak",
        "feed.refreshFailed": "Yenileme başarısız", "feed.refreshed": "Beslenme yenilendi",
        "feed.sidebar": "Kenar çubuğu", "nav.me": "Ben"
    },
    "uk": {
        "feed.commentQueuedOffline": "Коментар поставлено в чергу. Буде опубліковано після повторного підключення.",
        "feed.postQueuedOffline": "Пост поставлено в чергу. Буде опубліковано після повторного підключення.",
        "feed.offlineQueueFailed": "Не вдалося поставити в чергу. Спробуйте ще раз.",
        "feed.profile": "Профіль", "feed.refreshing": "Оновлення...",
        "feed.pullToRefresh": "Потяніть для оновлення", "feed.releaseToRefresh": "Відпустіть для оновлення",
        "feed.refreshFailed": "Помилка оновлення", "feed.refreshed": "Стрічку оновлено",
        "feed.sidebar": "Бічна панель", "nav.me": "Я"
    },
    "uz": {
        "feed.commentQueuedOffline": "Izoh navbatga qo'shildi. Onlaynga qaytganda nashr etiladi.",
        "feed.postQueuedOffline": "Post navbatga qo'shildi. Onlaynga qaytganda nashr etiladi.",
        "feed.offlineQueueFailed": "Navbatga qo'shish muvaffaqiyatsiz tugadi. Qayta urinib ko'ring.",
        "feed.profile": "Profil", "feed.refreshing": "Yangilanmoqda...",
        "feed.pullToRefresh": "Yangilash uchun torting", "feed.releaseToRefresh": "Yangilash uchun qo'ying",
        "feed.refreshFailed": "Yangilash muvaffaqiyatsiz tugadi", "feed.refreshed": "Tazjima yangilandi",
        "feed.sidebar": "Yon panel", "nav.me": "Men"
    },
    "vi": {
        "feed.commentQueuedOffline": "Bình luận đã được đưa vào hàng đợi. Sẽ được đăng khi bạn trực tuyến.",
        "feed.postQueuedOffline": "Bài đăng đã được đưa vào hàng đợi. Sẽ được đăng khi bạn trực tuyến.",
        "feed.offlineQueueFailed": "Không thể đưa vào hàng đợi. Vui lòng thử lại.",
        "feed.profile": "Hồ sơ", "feed.refreshing": "Đang làm mới...",
        "feed.pullToRefresh": "Kéo để làm mới", "feed.releaseToRefresh": "Thả để làm mới",
        "feed.refreshFailed": "Làm mới thất bại", "feed.refreshed": "Feed đã được làm mới",
        "feed.sidebar": "Thanh bên", "nav.me": "Tôi"
    },
    "yo": {
        "feed.commentQueuedOffline": "Asọtun liẹ̀ lọ́ sí àtẹ̀yìnwá. Yóò ṣàfihàn nígbà tí o bá tún bá ìlànà.",
        "feed.postQueuedOffline": "Ìpost lọ́ sí àtẹ̀yìnwá. Yóò ṣàfihàn nígbà tí o bá tún bá ìlànà.",
        "feed.offlineQueueFailed": "Kò ṣéé láti fi sí àtẹ̀yìnwá. Gbìyìnjú lẹ́ẹ̀kansi.",
        "feed.profile": "Àwòrán ẹni", "feed.refreshing": "Ṣàfihàn tuntun...",
        "feed.pullToRefresh": "Fa láti ṣàfihàn tuntun", "feed.releaseToRefresh": "Dá sílẹ̀ láti ṣàfihàn tuntun",
        "feed.refreshFailed": "Ṣàfihàn tuntun kò ṣéé", "feed.refreshed": "Àwọn ìròyìn ti ṣàfihàn tuntun",
        "feed.sidebar": "Ọ̀nà apá", "nav.me": "Emi"
    },
    "zh": {
        "feed.commentQueuedOffline": "评论已排队。恢复在线后将发布。",
        "feed.postQueuedOffline": "帖子已排队。恢复在线后将发布。",
        "feed.offlineQueueFailed": "排队失败。请重试。",
        "feed.profile": "个人资料", "feed.refreshing": "正在刷新...",
        "feed.pullToRefresh": "下拉刷新", "feed.releaseToRefresh": "释放刷新",
        "feed.refreshFailed": "刷新失败", "feed.refreshed": "动态已刷新",
        "feed.sidebar": "侧边栏", "nav.me": "我"
    },
    "zu": {
        "feed.commentQueuedOffline": "Ukuphawula kukulindelwe. Kuzokushicilelwa lapho ubuyela online.",
        "feed.postQueuedOffline": "Ukuphostwa kukulindelwe. Kuzokushicilelwa lapho ubuyela online.",
        "feed.offlineQueueFailed": "Kuhlulekile ukukulindela. Zama futhi.",
        "feed.profile": "Iphrofayili", "feed.refreshing": "Kuvuselela...",
        "feed.pullToRefresh": "Donsa ukuze uvuselele", "feed.releaseToRefresh": "Khulula ukuze uvuselele",
        "feed.refreshFailed": "Kuvuselela kwehlulekile", "feed.refreshed": "Ukuphakelwa kuvuseleliwe",
        "feed.sidebar": "I-sidebar", "nav.me": "Mina"
    }
}

def main():
    print("=" * 80)
    print("MENU TRANSLATION SUGGESTIONS GENERATOR")
    print("=" * 80)
    print(f"\n📋 Generating suggestions for {len(MISSING_KEYS)} missing keys across {len(LANGUAGES)} languages")
    
    suggestions = {
        "metadata": {
            "generated_at": datetime.now().isoformat(),
            "reference_source": "en.json",
            "total_keys": len(MISSING_KEYS),
            "languages": LANGUAGES
        },
        "suggestions": {}
    }
    
    for lang in LANGUAGES:
        lang_suggestions = {}
        for key in MISSING_KEYS:
            en_text = EN_TEXTS[key]
            translated = TRANSLATION_SUGGESTIONS.get(lang, {}).get(key, "")
            lang_suggestions[key] = {
                "en": en_text,
                "suggested_translation": translated,
                "note": "AI-generated suggestion - verify with native speaker"
            }
        suggestions["suggestions"][lang] = lang_suggestions
        print(f"   ✅ {lang} ({LANGUAGE_NAMES.get(lang, lang)})")
    
    output_file = LOCALES_DIR / "menu_translation_suggestions.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(suggestions, f, indent=2, ensure_ascii=False)
    print(f"\n✅ Saved JSON: {output_file}")
    
    # Generate markdown
    md_lines = ["# Menu Translation Suggestions", "",
                f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                f"**Reference:** `en.json`", f"**Missing Keys:** {len(MISSING_KEYS)}",
                f"**Languages:** {len(LANGUAGES)}", "", "---", ""]
    
    for lang in LANGUAGES:
        lang_name = LANGUAGE_NAMES.get(lang, lang.upper())
        md_lines.append(f"## {lang_name} ({lang.upper()})")
        md_lines.append("")
        md_lines.append("| Key | English Text | Suggested Translation |")
        md_lines.append("|-----|--------------|---------------------|")
        for key in MISSING_KEYS:
            en_text = EN_TEXTS[key]
            suggested = TRANSLATION_SUGGESTIONS.get(lang, {}).get(key, "")
            md_lines.append(f"| `{key}` | {en_text} | {suggested} |")
        md_lines.append("")
        md_lines.append("---")
        md_lines.append("")
    
    md_file = LOCALES_DIR / "menu_translation_suggestions.md"
    with open(md_file, 'w', encoding='utf-8') as f:
        f.write("\n".join(md_lines))
    print(f"✅ Saved Markdown: {md_file}")
    
    print("\n" + "=" * 80)
    print("GENERATION COMPLETE")
    print("=" * 80)
    print("\n📁 Files created:")
    print(f"   - {output_file.name}")
    print(f"   - {md_file.name}")
    print("\n⚠️  Note: These are AI-generated suggestions.")
    print("   Please verify with native speakers before applying.")
    
    return 0

if __name__ == "__main__":
    import sys
    sys.exit(main())
