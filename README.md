<div align="center">

<img src="static/mascot.jpg" width="120" alt="kiri" />

# kiri

минималистичный локальный beat studio: загрузка по ссылке, чистка бита и анализ bpm, key и detune

[![python](https://img.shields.io/badge/python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org)
[![fastapi](https://img.shields.io/badge/fastapi-0.110+-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![yt-dlp](https://img.shields.io/badge/yt--dlp-latest-FF0000?style=flat-square&logo=youtube&logoColor=white)](https://github.com/yt-dlp/yt-dlp)
[![ffmpeg](https://img.shields.io/badge/ffmpeg-required-007808?style=flat-square&logo=ffmpeg&logoColor=white)](https://ffmpeg.org)

[![статус](https://img.shields.io/badge/статус-активно-5dd39e?style=flat-square)](https://github.com/whoisquickyyy/kiri)
[![интерфейс](https://img.shields.io/badge/ui-dark%20minimal-15151b?style=flat-square)](#возможности)

</div>

приложение работает локально через **fastapi**, **yt-dlp**, **ffmpeg** и
**librosa**: закидываешь ссылку на бит, получаешь готовый файл в `output/`,
оценку темпа, тональности и детюна, встроенный плеер и быстрое копирование
мета-тега.

## возможности

### загрузка и фоллбэки

- скачивание аудио по ссылке через `yt-dlp` с перебором клиентов и форматов
- аккуратные паузы и повторы при временных ответах `503` или проблемах с
  доступностью формата
- выгрузка готовых файлов в локальную папку `output/` с очисткой временной
  директории `_tmp/`

### подготовка бита через ffmpeg

- обрезка тишины в начале и конце по настраиваемому порогу (`-55 dB` по умолчанию)
- выбор запаса громкости (`headroom`: `0 dB`, `-3 dB`, `-6 dB`) под запись или
  сведение
- экспорт в `WAV 24-bit / 44.1 kHz` (stereo) или `MP3 320 kbps`

### анализ звука

- оценка темпа (`BPM`) с проверкой половинного темпа
- определение тональности (`Key`) через хроматический анализ и профили
- расчёт отклонения строя (`Detune`) в центах и герцах относительно `A4 = 440 Hz`

### интерфейс и очередь

- тёмный минималистичный интерфейс с маскотом **kiri** и плавными анимациями
- поповер **«очередь обработки»** в правом верхнем углу с живым статусом
  выполнения, ошибками и историей сессии
- поповер **«настройки»** с сохранением параметров в браузере и быстрые чипы
  под полем ссылки
- кнопка **«тег»** для копирования строки `[BPM · Key · Detune] Название` в буфер
  обмена

## требования

перед запуском понадобятся:

- **python 3.10+** (на windows при установке отметь *add python to path*)
- **ffmpeg**, доступный в системном `PATH`:
  - windows: `winget install Gyan.FFmpeg` (после установки перезапусти терминал)
  - macos: `brew install ffmpeg`
  - linux (debian/ubuntu): `sudo apt install ffmpeg`

## запуск

### через скрипт

- **windows:** запусти `start.bat` двойным кликом — скрипт поднимет `.venv`,
  поставит зависимости, откроет `http://127.0.0.1:8000` и запустит сервер
- **macos / linux:**
  ```bash
  chmod +x start.sh
  ./start.sh