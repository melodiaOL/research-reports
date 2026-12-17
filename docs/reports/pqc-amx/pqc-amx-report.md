# PQC-AMX 在 Apple M2 Pro 的重現測試

## 摘要

PQC-AMX 論文用 Apple AMX 加速 Saber 的多項式及矩陣運算，以及 FrodoKEM 的矩陣乘法和取樣，並在 M1、M3 上量測。本文在 M2 Pro 驗證作者的實作，並測量相同參數下 AMX 與 NEON 的耗時。跨晶片結果用來檢查加速方向，原論文週期數的重現仍需相同晶片與計數器條件。

[論文及摘要](https://opencryptology.org/2024/195) · [論文全文與效能表](https://www.ac.uma.es/arith2024/papers/PQC-AMX%21%20Accelerating%20Saber%20and%20FrodoKEM%20on%20the%20Apple%20M1%20and%20M3%20SoCs.pdf) · [作者程式](https://github.com/dgazzoni/PQC-AMX/tree/18cce3b4cd17bca25f8b80f00efbd71afb1b0042)

## 環境與重跑方式

2026-12-18，Apple M2 Pro，arm64 macOS 26.3.1 (a)，Apple clang 17.0.0，CMake 3.31.10。作者專案固定在 `18cce3b4cd17bca25f8b80f00efbd71afb1b0042`，GoogleTest 固定在該 commit 所指的 `a7f443b80b105f940225332ed3c31f2790092f47`。AnySearch API 無法連線，原始文件以內建網頁搜尋查閱。

從本報告所在目錄執行以下命令可重跑，需有 Git、Python 3、Xcode 命令列工具與下載權限。

```sh
git clone https://github.com/dgazzoni/PQC-AMX.git PQC-AMX
git -C PQC-AMX checkout --detach 18cce3b4cd17bca25f8b80f00efbd71afb1b0042
git -C PQC-AMX submodule update --init --recursive
python3 -m venv .pqc-amx-venv
.pqc-amx-venv/bin/python -m pip --isolated install cmake==3.31.10
.pqc-amx-venv/bin/cmake -S PQC-AMX -B amx-build -DCMAKE_BUILD_TYPE=Release
.pqc-amx-venv/bin/cmake --build amx-build --parallel 8
.pqc-amx-venv/bin/ctest --test-dir amx-build --output-on-failure --no-tests=error --parallel 4
python3 pqc-amx-wall-clock.py amx-build "wall-clock-$(date +%Y%m%d-%H%M%S)"
```

建置時確認 `Detected CPU` 與實機型號相符。正確性通過條件是PQC-AMX 儲存庫註冊的 CTest 案例全數通過，包含共享秘密一致性、內部運算及已知答案（KAT）。效能使用作者已編譯的 benchmark 與函式庫，重新連結為單調時鐘版，以相同執行檔名稱運行，各目標暖機兩次、採樣三次。輸出以 ns 記錄，每個程序的內層迭代次數及聚合方式沿用作者程式。加速比定義為 NEON 耗時除以 AMX 耗時，大於 1 代表 AMX 較快。

## 測試結果

| 測項 | 預期結果 | 實際結果 | 狀態 | 證據 |
|---|---|---|---|---|
| 環境與原生建置 | CMake 辨識 M2，Release 建置成功 | 辨識為 M2，建置結束碼 0 | 通過 | [原生建置](build.txt) |
| 功能與 KAT | PQC-AMX 儲存庫註冊的 CTest 案例全部通過 | 1,065／1,065 通過，含 66 項 KAT、144 項 4× KEM 功能測試，總耗時 104.17 秒 | 通過 | [CTest](ctest.txt) |
| 代表性效能 | 14 個目標各產生三份正值量測，判斷加速方向 | 42 份正式量測，腳本結束碼 0。FrodoKEM-640-AES 三項單筆 KEM 運算皆加速，Saber 結果隨操作和 AMX 版本而異 | 通過 | [指令及量測輸出](timing.txt) |
| 論文週期數與完整效能矩陣 | 在對應硬體上比較 cycles，涵蓋各參數、配置及批次 | 本機為 M2 Pro，週期計數所需的 sudo 要求互動驗證。替代量測只涵蓋下表 | 未執行 | [權限檢查](permission.txt) |
| 取樣時間實驗 | 依作者實驗比較各種取樣輸入下的時間 | 這輪僅驗證取樣的功能結果，取樣時間未測 | 未執行 | [CTest](ctest.txt) |

| 階段 | 收到的內容 | 實際指令與輸出 | 驗證結果 | 證據 |
|---|---|---|---|---|
| 本機預檢 | arm64 macOS 和 Apple clang | `uname -sm` 回傳 Darwin arm64，`git ls-remote` 在原沙箱結束碼 128 | 確認架構及下載阻礙 | [預檢](environment.txt) |
| 原始碼與工具 | 公開 GitHub 專案及 CMake 套件 | `git ls-remote` 重試成功，`git checkout`、子模組初始化與 `pip install` 成功 | 固定程式及工具版本 | [連線重試](github.txt) · [安裝](setup.txt) |
| 建置 | 論文對應 commit | `cmake --build` 兩輪皆成功，第一輪晶片欄位空白，第二輪辨識為 M2 | 使用第二輪產物 | [原生建置摘錄](build.txt) |
| 正確性 | 原生 Release 產物 | `ctest` 回傳 1,065 項通過 | 通過 | [CTest](ctest.txt) |
| 效能 | 同一原生建置的 benchmark 和函式庫 | `sudo -n -l` 要求密碼，單調時鐘腳本結束碼 0 | 已取得 ns 耗時 | [權限](permission.txt) · [計時](timing.txt) |

## 同機效能比較

兩個演算法皆使用堆疊配置。Saber 使用 BHK 的 Saber 參數集，FrodoKEM 使用 640-AES。表格數字是三次正式程序輸出的中位數，單位為 ns／呼叫，4× 列為 ns／四筆批次。每次程序內，Saber KEM 與運算子測項使用 1,024 次迭代，FrodoKEM KEM 使用 100 次、矩陣乘法使用 1,024 次。Saber 運算子內取平均，其餘取中位數。

| 演算法與操作 | NEON（ns） | AMX（ns） | NEON／AMX |
|---|---:|---:|---:|
| Saber AMX 多項式法 · KeyGen | 9,333 | 11,917 | 0.78× |
| Saber AMX 多項式法 · Encaps | 11,916 | 15,084 | 0.79× |
| Saber AMX 多項式法 · Decaps | 11,875 | 15,291 | 0.78× |
| Saber AMX 矩陣法 · KeyGen | 9,333 | 8,709 | 1.07× |
| Saber AMX 矩陣法 · Encaps | 11,916 | 11,917 | 1.00× |
| Saber AMX 矩陣法 · Decaps | 11,875 | 12,167 | 0.98× |
| Saber AMX 多項式法 · MatrixVectorMulRound | 3,511 | 5,949 | 0.59× |
| Saber AMX 矩陣法 · MatrixVectorMulRound | 3,511 | 1,856 | 1.89× |
| FrodoKEM · KeyGen | 137,167 | 126,916 | 1.08× |
| FrodoKEM · Encaps | 177,042 | 155,542 | 1.14× |
| FrodoKEM · Decaps | 174,542 | 153,708 | 1.14× |
| FrodoKEM · A×s + e | 75,042 | 71,417 | 1.05× |
| FrodoKEM · A×s + e (matmul only) | 32,459 | 24,000 | 1.35× |
| FrodoKEM · s×A + e | 84,042 | 66,167 | 1.27× |
| FrodoKEM · s×A + e (matmul only) | 40,625 | 16,208 | 2.51× |
| FrodoKEM · Encaps 4× | 466,833 | 290,458 | 1.61× |
| FrodoKEM · Decaps 4× | 460,333 | 285,625 | 1.61× |
| FrodoKEM · s×A + e 4× | 231,708 | 71,542 | 3.24× |
| FrodoKEM · s×A + e 4× (matmul only) | 186,709 | 19,875 | 9.39× |

## 結論與限制

- 在 M2 Pro 上，FrodoKEM-640-AES 的單筆 KEM 整體加速約 1.08–1.14×，4× Encaps／Decaps 約 1.61×。4× 純矩陣乘法約 9.39×，納入矩陣生成等工作後，同一子測項約 3.24×，顯示整體效能仍受其他操作所占時間影響。
- Saber 的 AMX 矩陣法使 `MatrixVectorMulRound` 中位數約快 1.89×，但三次獨立量測的耗時有較大波動。完整 KEM 的 KeyGen 約快 1.07×，Encaps 相近，Decaps 略慢。AMX 多項式法在本輪較慢。
- 量測在單一主機依序執行，沿用原作者的暖機次數和執行緒 QoS，未套用作者完整冷卻間隔，也未控制所有背景程式或電源條件。單調時鐘含排程和頻率等影響，計時解析度也會影響細小差異的解讀。這輪數據支持已測配置的加速方向，無法用來驗證論文 M1／M3 的確切週期數或取樣時間結論。

在符合論文硬體條件並具管理員權限的機器上，可依作者 README 從一份新的隔離 checkout 執行 `sudo caffeinate ./run_benchmarks.sh`，保存腳本的原始輸出和各結果檔，再按晶片、參數、AES／SHAKE、配置方式與批次對照論文表格。腳本會重建 checkout 裡的 `build` 目錄，且可能提示覆寫既有結果，請使用新的 checkout。[作者 benchmark 說明](https://github.com/dgazzoni/PQC-AMX/tree/18cce3b4cd17bca25f8b80f00efbd71afb1b0042#running-benchmarks)

**論文與測試來源**　測試來自 PQC-AMX 儲存庫，由 CTest 執行，涵蓋運算子、共享秘密一致性及已知答案測試（KAT）。 論文作者為 Décio Luiz Gazzoni Filho、Guilherme Brandão、Gora Adj、Arwa Alblooshi、Isaac A. Canales-Martínez、José Chávez-Saab、Julio López。[論文作者與來源](https://opencryptology.org/2024/195)
