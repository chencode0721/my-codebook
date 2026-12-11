# 個人競程筆記（v0.3.0 共用排版）

`notes/` 是競賽版；`personal/` 是自己的速查筆記。兩者使用同一個 `generate.py`、`config.json` 與 `template/layout.tex`，但內容與輸出獨立。

只記錄自己想留下的知識，不需要題號、狀態、標籤或固定欄位。在 `personal/分類/` 新增 Markdown 即可，第一個 `#` 是筆記標題，依檔名排序。建議分類：`01_CPP`、`02_Math`、`03_Data_Structure`、`04_Algorithm`、`05_Techniques`。沒有筆記的分類不用建立。

- `python generate.py`：競賽版 `dist/codebook.pdf`。
- `python generate_personal.py`：個人版 `dist/personal.pdf`。

個人版繼承競賽版的所有排版設定（含頁首、隊名、印章區、三欄目錄、雙欄正文、字體、邊距）。分類標題及 PDF 中繼資料獨立。若要使用最新中文靠左對齊設定，請確認競賽版已套用之前的中文間距更新包。

GitHub 上傳後，由 Build Personal Codebook 工作流程編譯，從 Actions Artifacts 下載 personal-codebook。個人筆記如放在公開儲存庫，原始 Markdown 可被他人查看。

此更新包不覆蓋競賽版檔案。上一版 `template/personal.tex` 已不再使用，可以刪除或留著。若曾上傳題解收藏版，舊題解與舊 `tests/test_personal.py` 需自行移走；此更新包不會刪除任何檔案。
