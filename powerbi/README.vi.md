# Dashboard Power BI

*English: [README.md](README.md)*

Bốn trang, rộng 1280 px: mỗi câu hỏi nghiên cứu một trang, thêm một trang kiểm tra độ vững.

| Trang | Kích thước | Nội dung | Ảnh mẫu |
|---|---|---|---|
| RQ1 | 1280 × 1211 | Gian lận tập trung ở đâu: Pareto merchant, bảng category, vị trí trên mạng, đường tập trung theo khách | [preview_rq1.png](assets/preview_rq1.png) |
| RQ2 | 1280 × 1402 | Merchant trung tâm và cầu nối: bản đồ, bảng "họ là ai", ba biểu đồ chấm hai nhóm | [preview_rq2.png](assets/preview_rq2.png) |
| RQ3 | 1280 × 1423 | Cộng đồng: mạng, tỷ lệ gian lận theo cộng đồng, ma trận category, độ mạnh liên kết theo cộng đồng | [preview_rq3.png](assets/preview_rq3.png) |
| Validation | 1280 × 1266 | Bảng độ vững, cộng đồng sạch qua bốn phiên bản, kết quả thật so với xáo trộn, giới hạn | [preview_validation.png](assets/preview_validation.png) |

Ảnh mẫu do script vẽ bằng số liệu thật. Chúng cho thấy thiết kế; trang Power BI khớp với ảnh mẫu, lệch tối đa vài pixel.

## Dashboard được dựng thế nào

Mọi phần cố định được các script Python trong [scripts/](scripts/) vẽ vào **một ảnh nền cho mỗi trang**: tiêu đề, phụ đề, khung, chú thích, chú giải, dòng chữ nhỏ dưới mỗi thẻ, vạch trung vị của biểu đồ chấm và nhãn của các cầu nối. Power BI chỉ giữ phần lấy từ dữ liệu: chữ lớn của thẻ, biểu đồ, bảng và ảnh mạng, đặt đúng tọa độ trên nền.

Mọi con số trên trang đều đọc từ CSV, và mọi câu nêu kết quả đều được `assert` kiểm tra trước khi vẽ. Khi kết quả notebook đổi, chạy lại script là các trang đổi theo.

| Thư mục | Nội dung |
|---|---|
| `scripts/` | `make_rq1_assets.py` … `make_validation_assets.py` (ảnh nền, ảnh mạng, CSV dashboard, measure, ảnh mẫu), `make_pbip.py` (dự án Power BI), `network_layout.py`, `map_draw.py`, `paths.py` |
| `assets/` | Ảnh nền `bg_*.png`, ảnh mạng `img_*.png`, ảnh mẫu `preview_*.png`, theme `theme_light.json` |
| `data/` | CSV chỉ dùng cho dashboard (`*_dash.csv`, `rq3_dotplot.csv`, …) |
| `measures/` | Measure DAX dạng script TMDL, mỗi trang một file |
| `pbip/` | Dự án Power BI (báo cáo và mô hình dữ liệu ở dạng văn bản) |
| `BankSim_dashboard.pbix` | Dashboard đúng như đã dựng và trình bày |

## Ba cách mở dashboard

### A. Mở file .pbix (nhanh nhất)
Mở `BankSim_dashboard.pbix` bằng Power BI Desktop. Dữ liệu nằm sẵn trong file nên bốn trang hiện ngay.

File được dựng trên máy tác giả: truy vấn trỏ tới `C:\Users\…\DA\…`, và mô hình còn vài bảng của các phiên bản trang cũ mà không visual nào dùng. Muốn Refresh bằng kết quả bạn tự chạy, dùng **Transform data → Data source settings → Change source** cho từng CSV, hoặc dùng cách B.

### B. Mở dự án Power BI (nên dùng khi dựng lại từ kết quả của bạn)
`pbip/BankSim.pbip` là cùng báo cáo đó ở dạng văn bản (báo cáo PBIR + mô hình TMDL). Mô hình chỉ gồm 13 bảng các trang dùng, một quan hệ và các measure trong `measures/`. Mọi đường dẫn CSV bắt đầu bằng tham số `ProjectFolder`.

1. Chạy toàn bộ (`python reproduce.py` ở thư mục gốc repo) để có `outputs/` và `powerbi/data/`.
2. Mở `pbip/BankSim.pbip` bằng Power BI Desktop bản mới. Nếu phiên bản của bạn yêu cầu, bật trong *File → Options → Preview features*: **Power BI Project (.pbip) save option**, **Store semantic model using TMDL format** và **Store reports using enhanced metadata format (PBIR)**.
3. *Home → Transform data → Edit parameters* → đặt `ProjectFolder` là thư mục repo đã clone, **kết thúc bằng dấu `\`**, ví dụ `C:\Users\me\banksim-fraud-network\`.
4. *Home → Refresh*. So từng trang với ảnh mẫu.

`python powerbi/scripts/make_pbip.py` sinh lại mô hình dữ liệu từ các CSV và file measure, chép ảnh nền mới nhất vào báo cáo, và kiểm tra mọi trường visual dùng đều có trong mô hình. `reproduce.py` đã chạy sẵn bước này.

### C. Dựng tay
Làm theo các bước dưới đây. Tọa độ và thiết lập lấy đúng từ định nghĩa báo cáo của dashboard đã dựng.

---

## Dựng báo cáo bằng tay

### 0. Chuẩn bị
- Chạy toàn bộ (`python reproduce.py`), hoặc ít nhất notebook và bốn script `make_*_assets.py`.
- Power BI Desktop có **TMDL view** (các bản gần đây đều có).
- *View → Themes → Browse for themes* → `powerbi/assets/theme_light.json`.

### 1. Nạp dữ liệu
*Home → Get data → Text/CSV*, từng file một, rồi **Load**. Giữ tên file làm tên bảng.

| Bảng | File |
|---|---|
| `dataset_summary` | `outputs/tables/dataset_summary.csv` |
| `rq1_merchant_concentration` | `outputs/tables/rq1_merchant_concentration.csv` |
| `rq1_customer_concentration` | `outputs/tables/rq1_customer_concentration.csv` |
| `rq1_category_dash` | `powerbi/data/rq1_category_dash.csv` |
| `rq2_cards_dash`, `rq2_who_dash`, `rq2_groups_dash` | `powerbi/data/` |
| `rq3_cards_dash`, `rq3_dotplot`, `rq3_matrix_dash`, `rq3_tiestrength_dash` | `powerbi/data/` |
| `val_clean_dash`, `val_perm_dash` | `powerbi/data/` |

Sau đó trong *Transform data* (Power Query):
- `val_perm_dash[gap_label]` và `rq2_who_dash[rank_label]`: kiểu dữ liệu **Text** (Power BI tự đoán là số).
- `rq1_merchant_concentration[category]` chứa mã như `es_health`. Đổi thành tên mà bảng category dùng: mở *Advanced Editor*, thêm một bước sau bước cuối:

```
CategoryNames = [es_sportsandtoys = "Sports & Toys", es_health = "Health", es_wellnessandbeauty = "Wellness & Beauty",
    es_travel = "Travel", es_hotelservices = "Hotel Services", es_leisure = "Leisure", es_home = "Home", es_hyper = "Hyper",
    es_otherservices = "Other Services", es_tech = "Tech", es_barsandrestaurants = "Bars & Restaurants",
    es_fashion = "Fashion", es_transportation = "Transportation", es_food = "Food", es_contents = "Contents"],
#"Category names" = Table.TransformColumns(#"Changed Type",
    {{"category", each Record.FieldOrDefault(CategoryNames, _, _), type text}})
```
(thêm dấu phẩy sau bước trước đó, và sau `in` trả về `#"Category names"`).

### 2. Measure (TMDL view)
Mở **TMDL view**, mở tab mới, dán toàn bộ nội dung một file, bấm **Apply**. Lặp lại cho từng file:

| File | Thêm |
|---|---|
| `measures/rq1_measures.tmdl` | Measure chữ lớn và dòng nhỏ của 6 thẻ RQ1; measure Pareto, category, khách; cột tính toán `rq1_category_dash[Category Name]` |
| `measures/rq2_measures.tmdl` | `RQ2 Big Links`, `RQ2 Big Ties`, `RQ2 Big Bridging`, `RQ2 Who Category Color` |
| `measures/rq3_measures.tmdl` | `RQ3 Big …` (4 thẻ), màu ô và màu chữ ma trận, `RQ3 Dot Color`, `RQ3 Tie Dot Color` |
| `measures/validation_measures.tmdl` | `Val B Label`, `Val C Color` |

Chữ lớn của thẻ trang RQ2, RQ3 là chữ đọc từ `*_cards_dash.csv`, nên tự đổi khi CSV đổi.

### 3. Mô hình
*Model view*: xóa mọi quan hệ Power BI tự tạo (nó hay nối các cột `merchant` hoặc `category`). Tạo **một** quan hệ:

- `rq1_merchant_concentration[category]` (nhiều) → `rq1_category_dash[Category Name]` (một), cross-filter **Single**.

Nhờ quan hệ này, bấm một dòng của bảng category trang RQ1 sẽ lọc biểu đồ Pareto. Các bảng khác không nối với nhau, nên bấm vào đâu cũng không làm đổi một con số tổng.

**Sort by column** (chọn cột → *Column tools → Sort by column*):

| Bảng | Cột | Sắp theo |
|---|---|---|
| `rq1_category_dash` | `category_label` | `sort_order` |
| `rq2_who_dash` | `rank_label` | `row_order` |
| `rq2_groups_dash` | `group` | `group_order` |
| `rq3_dotplot` | `cluster_nonfraud` | `cluster_order` |
| `rq3_matrix_dash` | `category_label` / `cluster_label` | `category_order` / `cluster_order` |
| `val_clean_dash` | `version` / `series` | `version_order` / `series_order` |
| `val_perm_dash` | `gap_label` | `gap_order` |

**Định dạng cột** (*Column tools → Format*): mọi cột `fraud_rate` dạng phần trăm, 1 chữ số thập phân; `rq1_customer_concentration[pct_customers]` phần trăm, 0 chữ số; `rq2_who_dash[tie_strength]` 1 chữ số, `rq2_who_dash[bridge_score]` 2 chữ số; `val_clean_dash[share]` phần trăm, 0 chữ số.

### 4. Trang
Tạo bốn trang RQ1, RQ2, RQ3, Validation. Mỗi trang, mở *Format page*:
- **Canvas settings**: Type Custom, rộng 1280, cao theo bảng ở đầu file; Vertical alignment Top.
- **Canvas background**: Image = `powerbi/assets/bg_<trang>.png` (`bg_rq1.png`, `bg_rq2.png`, `bg_rq3.png`, `bg_validation.png`), Image fit **Fill**, Transparency **0%**. (Ảnh đúng bằng 2 lần kích thước trang nên Fill không làm méo.)
- *View → Page view → Fit to width*.

Với mọi visual dưới đây: *Format → General → Effects → Background* **Off**, *Title* **Off** để thấy ảnh nền. Tọa độ đặt ở *General → Properties → Size and position*.

**Thẻ.** Dùng visual **Card** (không phải *Card (classic)*). Callout value: Segoe UI Semibold, 24 pt, màu `#101828` nếu không ghi khác, căn **giữa**; *Label* Off; *Outline* Off. Dòng chữ nhỏ dưới mỗi thẻ nằm trong ảnh nền ở RQ2, RQ3; ở RQ1 nó là một card thứ hai dùng measure `Sub …`, 9 pt, màu `#667085`.

### 5. Trang RQ1

| Visual | X | Y | W | H | Trường và thiết lập |
|---|---|---|---|---|---|
| Card | 37 | 120 | 179 | 50 | `KPI Transactions` |
| Card | 243 | 122 | 179 | 50 | `KPI Fraud Transactions` |
| Card | 448 | 122 | 179 | 50 | `KPI Fraud Rate` |
| Card | 653 | 122 | 179 | 50 | `KPI Customers` |
| Card | 858 | 122 | 179 | 50 | `KPI Merchants` |
| Card | 1063 | 122 | 179 | 50 | `KPI Fraud Merchants` |
| Card (dòng nhỏ) | 38 / 243 / 448 / 653 / 1063 | 172 | 179 | 28 | `Sub Transactions`, `Sub Fraud Transactions`, `Sub Fraud Rate`, `Sub Customers`, `Sub Fraud Merchants`; 9 pt, `#667085` |
| Card (dòng nhỏ) | 845 | 170 | 205 | 28 | `Sub Merchants Range`; 8 pt, `#667085` |
| A. Line and clustered column chart | 44 | 346 | 696 | 267 | xem dưới |
| B. Table | 780 | 362 | 462 | 295 | xem dưới |
| C. Image | 314 | 753 | 426 | 414 | `assets/img_rq1_h0.png`, Image fit **Fit** |
| D. Line chart | 780 | 787 | 456 | 298 | xem dưới |

**A. Pareto merchant.** X-axis `rq1_merchant_concentration[rank]` (đổi tên *Fraud rank*); Column y-axis `Pareto Fraud Count` (*Fraud transactions*); Line y-axis theo thứ tự: `Pareto Cum Fraud` (*Cumulative share of fraud*), `Pareto Cum Tx` (*Cumulative share of transactions*), `Pareto Fraud Milestone`. Tooltips: `merchant`, `category`, `tx`, `fraud_rate`. Sắp xếp theo `Pareto Fraud Count` giảm dần.
- X-axis: type **Continuous**, khoảng 0.5–50.5, tiêu đề *Fraud rank* (8 pt). Y-axis 0–2000, tiêu đề *Fraud transactions* (8 pt). Secondary y-axis 0–1, tiêu đề *Cumulative share* (8 pt).
- Columns: màu → *fx* → Field value → `Pareto Bar Color` (5 cột đầu đỏ đậm, còn lại đỏ nhạt).
- Lines: `Pareto Cum Fraud` `#344054`, nét 2; `Pareto Cum Tx` `#3B6FE0`, nét 2, **đứt**; `Pareto Fraud Milestone` nét 0, bật marker cỡ 7, `#344054`. Tắt marker ở hai series kia.
- Data labels bật, nhưng chỉ cho `Pareto Fraud Milestone` (Above, `#344054`, đậm).
- Analytics → X-axis constant line ở 5 và 10: `#98A2B3`, transparency 40%, nét 1, position Behind.

**B. Bảng category.** Cột: `rq1_category_dash[category_label]` (*Category (merchants)*), `Cat Share of Fraud` (*% of all fraud*), `Cat Fraud Rate` (*Fraud rate*), `Cat Share of Tx` (*% of transactions*). Sắp theo *Category (merchants)* tăng dần (cột sort-by đưa category có tỷ trọng gian lận lớn nhất lên đầu).
- Values 8 pt; column headers 8 pt, text wrap Off; grid row padding 0. Cột Category căn trái.
- Data bars (*Cell elements*): `% of all fraud`: thanh `#F5B5B7`, minimum 0, maximum highest value, axis `#FFFFFF`; `Fraud rate`: như trên nhưng maximum **1**. Không có data bar ở `% of transactions`.
- Độ rộng cột 124 / 96 / 92 / 97.

**D. Đường tập trung theo khách.** X-axis `rq1_customer_concentration[pct_customers]` (*Share of customers*); Y-axis `Cust Cum Fraud`, `Cust Cum Tx`, `Cust Fraud Milestone`.
- X-axis 0–1, tiêu đề *Share of customers (ranked by fraud count)* (8 pt). Y-axis bật, 0–1, 8 pt, gridlines `#EEF0F4`, tiêu đề *Cumulative share* (8 pt).
- Lines: `Cust Cum Fraud` `#344054`, nét 2; `Cust Cum Tx` `#3B6FE0`, nét 2, đứt; `Cust Fraud Milestone` nét 0, marker cỡ 7 `#344054`. Data labels chỉ cho `Cust Fraud Milestone`, Above, 8 pt.

**Edit interactions.** Chọn bảng B → *Format → Edit interactions* → trên Pareto chọn **Filter**. Bấm "Leisure (2)" thì còn 2 cột (hạng 5 và 11); hai đường và nhãn 59% / 75% giữ nguyên.

### 6. Trang RQ2

| Visual | X | Y | W | H | Trường và thiết lập |
|---|---|---|---|---|---|
| Card | 38 | 122 | 384 | 46 | `RQ2 Big Links` |
| Card | 448 | 122 | 384 | 46 | `RQ2 Big Ties` |
| Card | 858 | 122 | 384 | 46 | `RQ2 Big Bridging` |
| A. Image | 44 | 293 | 618 | 498 | `assets/img_rq2_map.png` |
| B. Table | 700 | 320 | 536 | 400 | xem dưới |
| C1. Scatter chart | 44 | 963 | 387 | 300 | lọc `panel` = degree; Y-axis 0–20 |
| C2. Scatter chart | 447 | 963 | 387 | 300 | lọc `panel` = w_degree; Y-axis 0–70 |
| C3. Scatter chart | 849 | 963 | 387 | 300 | lọc `panel` = betweenness; Y-axis 0–0.6 |

**B. Họ là ai.** Các cột của `rq2_who_dash` theo thứ tự: `rank_label` (*#*), `category_display` (*Category*), `links` (*Links*), `tie_strength` (*Tie strength*), `bridge_score` (*Bridge score*), `fraud_rate` (*Fraud rate*), đều *Don't summarize*. Sắp theo *#* tăng dần (1 … 10, rồi dòng "–" Bars & Restaurants). Values 10 pt; headers 10 pt; row padding 6; data bar cho *Fraud rate*: `#F5B5B7`, minimum 0, maximum 1, axis `#FFFFFF`.

**C. Ba biểu đồ chấm** (dựng C1 rồi copy hai lần). Từ `rq2_groups_dash`: Values `point_id` (*Don't summarize*; thiếu nó mọi chấm gộp thành một), X-axis `x` (Sum), Y-axis `y` (Sum), Legend `group`, Tooltips `merchant`, `category_label`, `fraud_rate`. Bộ lọc của visual: `panel`.
- Màu chấm: *No fraud* `#98A2B3`, *Has fraud* `#D92D20`; hình tròn; marker size −20 (thanh chỉnh cỡ ở mức nhỏ).
- X-axis 0.4–2.6, tắt trục, tắt tiêu đề. Y-axis bật (8 pt, `#98A2B3`), tắt tiêu đề, khoảng theo bảng. Gridlines bật cho C1 và C2, **tắt** cho C3 (đường lưới của betweenness vẽ trong ảnh nền, dưới vạch trung vị). Legend tắt, data labels tắt.
- Vạch trung vị, nhãn "No fraud / Has fraud" và nhãn cầu nối nằm trong ảnh nền, được đặt cho đúng các vùng vẽ này: giữ nguyên tọa độ, kích thước và khoảng trục.

**Edit interactions.** Với mỗi scatter và bảng: đặt **None** cho các visual còn lại của trang (ba scatter dùng chung một bảng).

### 7. Trang RQ3

| Visual | X | Y | W | H | Trường và thiết lập |
|---|---|---|---|---|---|
| Card | 38 | 122 | 282 | 50 | `RQ3 Big Communities` |
| Card | 346 | 122 | 282 | 50 | `RQ3 Big Fraud`, màu `#3B6FE0` |
| Card | 653 | 122 | 282 | 50 | `RQ3 Big Category` |
| Card | 960 | 122 | 282 | 50 | `RQ3 Big Ties`, màu `#3B6FE0` |
| A. Image | 44 | 348 | 516 | 389 | `assets/img_rq3_network.png` |
| B. Scatter chart | 616 | 323 | 620 | 330 | xem dưới |
| D. Matrix | 44 | 879 | 706 | 459 | xem dưới |
| E. Scatter chart | 790 | 879 | 446 | 420 | xem dưới |

**B. Tỷ lệ gian lận theo cộng đồng.** Từ `rq3_dotplot`: Values `merchant`, X-axis `x_jitter` (Sum), Y-axis `fraud_rate` (Sum), Tooltips `category`, `tx`, `fraud` (*Category*, *Transactions*, *Fraud transactions*). Legend để trống.
- Markers: màu → *fx* → Field value → `RQ3 Dot Color` (Low xám, Mild tím nhạt, High-A tím, High-B tím đậm, ngoài mạng xám nhạt); hình tròn, marker size −20.
- X-axis **0.5–5.45**, tắt. Y-axis **−0.1 đến 1**, 8 pt, tắt tiêu đề, bật gridlines. Legend tắt.

**D. Category × cộng đồng.** Từ `rq3_matrix_dash`: Rows `category_label` (*Category*), Columns `cluster_label`, Values `n_merchants` (Sum). Sắp dòng theo *Category* tăng dần.
- Cell elements: background color → *fx* → Field value → `RQ3 Matrix Cell Color`; font color → `RQ3 Matrix Font Color`. Values 9 pt, căn giữa; column headers 10 pt, căn giữa; row headers 10 pt, căn trái.
- Row và column subtotals **bật** (như bản đã dựng); bật đường kẻ ngang và dọc, nét 1.

**E. Độ mạnh liên kết theo cộng đồng.** Từ `rq3_tiestrength_dash`: Values `merchant`, X-axis `x` (Sum), Y-axis `w_degree` (Sum), Tooltips `category_label`, `w_degree`, `fraud_rate`.
- Markers: màu → *fx* → Field value → `RQ3 Tie Dot Color` (đỏ = có gian lận, xám = không); marker size −20.
- X-axis 0.4–4.6, tắt. Y-axis 0–70, tắt tiêu đề, **tắt gridlines** (vẽ trong ảnh nền, dưới vạch trung vị).

**Edit interactions.** Đặt **None** giữa B, D và E.

### 8. Trang Validation

| Visual | X | Y | W | H | Trường và thiết lập |
|---|---|---|---|---|---|
| B. Clustered bar chart | 41 | 677 | 536 | 336 | xem dưới |
| C. Clustered column chart | 620 | 645 | 616 | 316 | xem dưới |

Khung A (bảng độ vững) và D (giới hạn) nằm trong ảnh nền.

**B. Cộng đồng sạch qua bốn phiên bản.** Từ `val_clean_dash`: Y-axis `version`, X-axis `share` (Sum), Legend `series`. Sắp theo `version` tăng dần.
- Màu: *Clean community* `#98A2B3`, *All other communities* `#D92D20`.
- X-axis 0–1.3 (chừa chỗ cho nhãn), tắt trục. Y-axis bật, màu chữ `#101828`.
- Data labels bật; *Values → Value* = measure `Val B Label` ("1 of 17 (6%)"); vị trí Outside end. Legend bật, vị trí Top.

**C. Kết quả thật so với xáo trộn.** Từ `val_perm_dash`: X-axis `gap_label`, Y-axis `count` (Sum). Sắp theo `gap_label` tăng dần.
- Columns: màu → *fx* → Field value → `Val C Color` (khoảng cách thật màu đỏ).
- X-axis type Categorical, tắt tiêu đề. Y-axis 0–7000, display units **None**, tắt tiêu đề, bật gridlines. Data labels display units None.
- Vạch đỏ "Real gap" nằm trong ảnh nền, phía trên cột cuối.

**Edit interactions.** Đặt **None** giữa B và C.

### 9. So với ảnh mẫu

| Trang | Kiểm tra |
|---|---|
| RQ1 | Thẻ 594,643 · 7,200 · 1.21% · 4,112 · 50 · 30; nhãn Pareto 59% (hạng 5) và 75% (hạng 10); dòng "Leisure (2)": 6.6% · 95.0% · 0.08% |
| RQ2 | Thẻ No evidence · Hint only · No evidence; dòng 1 của bảng "Transportation (bridge)" 19 · 19.8 · 0.48 · 0.0%; mỗi biểu đồ 19 chấm xám và 25 chấm đỏ |
| RQ3 | Thẻ 4 · Differ · Partly · By community; khung B có 50 chấm; khung E: Low 17 chấm (1 đỏ), Mild 9 (6 đỏ), High-A và High-B mỗi nhóm 9 chấm đỏ |
| Validation | Thanh 1 of 17 / 1 of 18 / 1 of 16 / 1 of 16 so với 24 of 27 / 29 of 32 / 21 of 25 / 24 of 28; 8 cột, cột cuối (83) màu đỏ |

Nếu vạch trung vị hoặc nhãn trong ảnh nền không nằm đúng trên chấm, nghĩa là visual đã bị dời hoặc khoảng trục khác: so lại tọa độ và khoảng trục với các bảng trên.

## Khi phân tích thay đổi
Chạy lại `python reproduce.py`. Sau đó trong Power BI: thay bốn ảnh nền và ba ảnh mạng bằng file mới (với PBIP chỉ cần mở lại, vì `make_pbip.py` đã chép sẵn), rồi *Refresh*.
