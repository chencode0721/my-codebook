# Personal Codebook v0.1

繁體中文競程筆記生成器。只需新增 Markdown 或 C++ 原始檔，不必手動修改 LaTeX 章節。使用 Python 掃描、Pandoc 解析及語法上色、XeLaTeX 排版。範例內容為獨立撰寫的學習筆記，不是其他隊伍的原始碼或使用者的原始 AC 提交。

## 1. 不裝 LaTeX：先用 GitHub 網站

1. 解壓 ZIP，在 GitHub 建立新的空白 repository（例如 `my-codebook`）。公開 repository 的標準 GitHub-hosted runner 一般可免費使用；私人 repository 有方案額度。請勿上傳私密資料。
2. 將解壓後 `personal-codebook` **裡面**的內容上傳到 repository 根目錄。務必包含隱藏資料夾 `.github/workflows/codebook.yml`（用 Git 或 GitHub Desktop 最可靠）。預設分支使用 main 或 master。
3. 點 GitHub 的 Actions → Build Codebook → 最新成功執行紀錄 → Artifacts → codebook。下載並解壓得到 PDF。若首次未執行，可按 Run workflow 手動啟動；確認 Actions 已啟用。
4. 以後修改 `notes/` 內的檔案再 commit/push 到 main/master，或開 PR，會觸發重新建置。也可在 GitHub 網頁直接編輯 Markdown。

可選：若要線上公開最新版 PDF，進 Settings → Pages → Build and deployment → Source 選 GitHub Actions；再到 Settings → Secrets and variables → Actions → Variables 新增 repository variable `ENABLE_PAGES`，值填 `true`。回 Actions 手動 Run workflow 或推送更新。成功後從部署紀錄的網址開啟網站。預設不部署 Pages，以避免無意間公開筆記。若 repository 的 Pages 設定或方案不支援部署，仍可使用 Artifacts。

## 2. Windows 本機一鍵生成

安裝 Python 3.10+、Pandoc 和支援 XeLaTeX 的 TeX Live 或 MiKTeX，將執行檔加入 PATH。安裝系統字型 DejaVu Sans、DejaVu Sans Mono、Noto Sans CJK TC、Noto Sans Mono CJK TC（不包含在本專案）。TeX 需有 xeCJK、fancyhdr、titlesec、fvextra、needspace、tocloft 等套件；MiKTeX 可允許自動安裝缺少套件。先確認：

```powershell
python --version
pandoc --version
xelatex --version
```

雙擊 `build.bat`，或在專案根目錄的 PowerShell 執行：

```powershell
python generate.py
```

輸出 `dist/codebook.pdf`，同時保留完整生成的 `dist/codebook.tex` 和 `dist/build.log`。沒有第三方 Python 套件需要 pip 安裝。Windows 安裝流程尚未在實機驗證；可優先使用 GitHub Actions 避開本機環境配置。

Linux（Ubuntu）可安裝：

```bash
sudo apt-get update
sudo apt-get install -y pandoc texlive-xetex texlive-latex-extra texlive-lang-chinese texlive-fonts-recommended fonts-noto-cjk fonts-dejavu
python3 generate.py
```

## 3. 每天如何新增筆記

在 `notes/02_Math/03_LCM.md` 新增以下內容：

````markdown
---
problems:
  - UVA 11417
  - CF 123A
---
# LCM 最小公倍數

**觀念** 這裡寫你理解的原理。

$$\operatorname{lcm}(a,b)=\frac{ab}{\gcd(a,b)}$$

```cpp
long long lcm(long long a, long long b) {
    if (a == 0 || b == 0) return 0;
    return a / gcd(a, b) * b;
}
```

**注意** 這個示例假設 a、b 非負，且答案在 long long 範圍內。
````

題號只是示範 metadata 寫法，請換成實際對應題目。`problems` 可省略。程式碼以三個反引號加 `cpp` 標記。第一個一級標題會成為筆記標題，其餘標題變成小節。也可直接放 `.cpp`、`.hpp`、`.cc`、`.c`、`.h`、`.py`、`.java` 或 `.txt` 檔；會獨立收錄。不要同時放同一段內容的 `.md` 與 `.cpp`，除非你希望兩者都出現在 PDF。

## 4. 檔案架構與設定

```text
personal-codebook/
  notes/
    01_Basic/
    02_Math/
    03_Algorithm/
    04_Geometry/
    05_Mistakes/
  template/layout.tex
  template/index.html
  config.json
  generate.py
  build.bat
  tests/
  .github/workflows/codebook.yml
```

- `notes/` 下一層資料夾即大章節；新增資料夾即可新增章節。底下的筆記依完整相對路徑字母排序，建議以兩位數編號控制順序。
- `config.json` 可修改書名、版本、分類顯示名稱、單欄或雙欄（`columns` 設 1 或 2）、是否顯示 hash。
- `template/layout.tex` 負責全書外觀；目前 A4 雙欄與自動換行。
- Hash 為 SHA-256 前 8 字元：將 CRLF/CR 轉 LF、移除結尾換行後計算 UTF-8 位元組；保留所有其他空白。它是快速比對提示，不是完整安全驗證。要檢查檔案可在根目錄執行 `python -c "from pathlib import Path; from generate import checksum; print(checksum(Path('notes/01_Basic/02_Default.cpp').read_text(encoding='utf-8-sig')))"`。
- 題目索引由 Markdown 的 `problems` metadata 自動產生，並連到對應筆記；不會自動查詢 UVA 或 Codeforces，也不代表 AC 紀錄。

## 5. 目前版本範圍

已支援基本 Markdown（標題、段落、粗體、清單、程式碼區塊、行內程式碼、連結）、LaTeX 數學公式、繁中、可點擊目錄、索引和 SHA-256。圖片、寬表格、複雜 Markdown、跨文件相對連結與任意 LaTeX 指令不在 v0.1 保證範圍。原始碼是教學模板或片段，不會自動編譯 C++ 或驗證 AC。需要貼圖、測試題庫、刷題進度統計等可後續擴充。GitHub workflow 已附上但尚未在實際 repository 執行。

測試：`python -m unittest discover -s tests -v`。
