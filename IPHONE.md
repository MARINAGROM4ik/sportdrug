# Как обновить «Спортивный друг» с iPhone

Этот архив предназначен для репозитория MARINAGROM4ik/sportdrug с публикацией из корня main. В нём больше тысячи маленьких файлов. С телефона можно загрузить один ZIP в веб-редактор и распаковать его прямо там.

1. Скачай **sportdrug-2.2.zip** в приложение «Файлы». Оставь его в виде ZIP.
2. В Safari войди в GitHub под своим аккаунтом. Открой [страницу создания редактора для sportdrug](https://codespaces.new/MARINAGROM4ik/sportdrug), выбери ветку **main** и нажми **Create codespace**. У личного аккаунта есть включённая квота Codespaces. Если GitHub сообщает, что квота закончилась, можно выполнить команды ниже в обычной копии репозитория на компьютере.
3. В редакторе открой боковую панель **Explorer** (значок файлов). Удерживай палец на пустом месте списка файлов в корне **sportdrug** и выбери **Upload…**. Выбери ZIP в «Файлах». Если меню неудобно, в Safari включи «Запросить настольный веб-сайт». Запасной вариант загрузки: в командной палитре редактора выбери **File: Upload…**, предварительно выделив корневую папку.
4. Открой **☰ → Terminal → New Terminal**. Вставь весь блок. Он создаст отдельную ветку, проверит архив, распакует его, проверит каталог и отправит изменения в твой GitHub. Если имя ZIP получило суффикс вроде «(1)», сначала переименуй его в Explorer в **sportdrug-2.2.zip**.

```bash
git switch -c catalog-2-2 && \
python3 -m zipfile -t sportdrug-2.2.zip && \
python3 -m zipfile -e sportdrug-2.2.zip . && \
python3 tools/verify.py && \
git add index.html catalog.js sources.html catalog.csv surgut.csv data tools/*.py README.md IPHONE.md REPORT.md && \
git commit -m "Добавить городской каталог спортивных площадок" && \
git push -u origin catalog-2-2
```

5. Открой [сравнение веток](https://github.com/MARINAGROM4ik/sportdrug/compare/main...catalog-2-2). Нажми **Create pull request → Create pull request → Merge pull request → Confirm merge**. Проверь во вкладке **Actions**, что сборка Pages завершилась зелёной отметкой. В **Settings → Pages** для исходной конфигурации приложения выбираются **Deploy from a branch → main → /(root)**.
6. Открой [приложение](https://marinagrom4ik.github.io/sportdrug/?v=2.2). Под заголовком должна появиться версия **2.2**. Выбери **Сургут → Фитнес → Тренажёрный зал**, введи **Maison** и проверь выбор двух филиалов. Затем полностью закрой Mini App и снова открой его через @SportDrug_bot. При сохранении прежнего адреса Pages менять кнопку бота не требуется.
7. Заверши Codespace через **Stop codespace**. Чтобы освободить квоту хранения, после успешного слияния можно удалить этот Codespace на [странице Codespaces](https://github.com/codespaces).

При повторном выпуске используй новое имя ветки. Публикацию в main можно отменить через **Revert** в объединённом pull request. Подробности интерфейса приведены в [справке Codespaces](https://docs.github.com/en/codespaces/developing-in-a-codespace/creating-a-codespace-for-a-repository) и [справке GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).
