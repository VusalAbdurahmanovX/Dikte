# Diktə

Windows üçün Azərbaycan dilində lokal səsli yazı tətbiqi. Ctrl + Alt düymələrini basılı saxlayıb danışın. Düymələri buraxanda mətn aktiv redaktora yazılır.

![Diktənin nümunə məlumatları ilə görünüşü](preview.png)

## Quraşdırma

Windows x64, Git, Python 3.12 və mikrofon tələb olunur. PowerShell-i açın.

```powershell
git clone https://github.com/VusalAbdurahmanovX/Dikte.git
cd Dikte
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\pythonw.exe app.py
```

İlk açılışda faster-whisper Hugging Face-dən Whisper Small modelini endirir. Sonrakı açılışlarda model keşdən yüklənir. Tanıma kompüterdə CPU ilə aparılır. Model faylları bu layihəyə daxil deyil.

## İstifadə

- **Ctrl + Alt** basılı qaldığı müddətdə mikrofon açılır. Esc ilə ləğv edin. AltGr bəzi klaviaturalarda eyni kombinasiyanı yarada bilər.
- **Diktəyə başla** düyməsi ilə başladığınız yazını **Bitir** düyməsi ilə tamamlayın. Bu rejimdə mətn mübadilə buferinə kopyalanır. Diktə zamanı aktiv pəncərə dəyişərsə də mətn buferə köçürülür.
- **Ayarlar** bölməsində mikrofonu və səs çıxışını seçin. Saxlama standart quraşdırmada sönülüdür. Aktiv edəndə WAV və TXT faylları `%LOCALAPPDATA%\Dikte\history` qovluğuna yazılır. Fayllar şifrələnmir. Saxlamağı söndürəndə əvvəlki fayllar qalır.
- **Tarixçə** bölməsində səsi dinləyin, fasilə verin, davam edin və ya dayandırın. Qələm işarəsi mətn faylını yeniləyir. Proqram avtomatik təlim aparmır.
- Pəncərəni bağladıqda tətbiq sistem panelində qalır. Tam bağlamaq üçün **Çıxış** seçin. Arxa planda başlatmaq üçün `--hidden` parametrindən istifadə edin.
- İstəyə görə `--data` ilə başqa tarixçə qovluğu seçin. `--project` yalnız etibar etdiyiniz, uyğun XLS-R kodu və çəkiləri olan lokal mühit üçündür. Bu parametr göstərilən qovluqdan Python kodu işlədir.

## Sınaq

`.\.venv\Scripts\python.exe -m unittest test_input` Notepad inteqrasiyasını yoxlayır.

`.\.venv\Scripts\python.exe test_ui.py` müvəqqəti, səssiz WAV faylları ilə oxutma, fasilə, davam, avtomatik dayanma, axtarış və arxa plan rejimini yoxlayır. Sınaq üçün işlək səs çıxışı lazımdır.

## Lisenziya

Tətbiqin mənbə kodu MIT lisenziyası ilə paylaşılır. Üçüncü tərəf kitabxanalarının, şriftlərin və modellərin öz lisenziyaları qüvvədədir.
