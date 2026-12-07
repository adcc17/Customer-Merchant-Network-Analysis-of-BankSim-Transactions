# Bản đồ gian lận thanh toán số qua phân tích mạng merchant (BankSim)

*English: [README.md](README.md)*

Gian lận thường được nghiên cứu theo từng giao dịch riêng lẻ. Dự án này hỏi: những merchant **có chung khách hàng** có cho thấy gian lận tập trung ở đâu không? Từ 594,643 giao dịch thẻ mô phỏng (BankSim), dự án làm các bước sau:
- dựng mạng 50 merchant, nối với nhau qua những khách mà chúng có chung trong các giao dịch hợp lệ;
- đo vị trí của từng merchant trong mạng;
- tìm các cộng đồng merchant bằng phương pháp Louvain;
- so sánh gian lận theo vị trí, theo cộng đồng và theo category.

Kết quả được trình bày trên dashboard Power BI bốn trang.

Đồ án cá nhân cuối kỳ, môn *Research Through Data Visualisation* (FDA, Đại học Kinh tế Quốc dân). Kỹ thuật: phân tích mạng xã hội (phát hiện cộng đồng bằng Louvain, kèm các chỉ số trung tâm và trực quan hóa mạng).

## Câu hỏi nghiên cứu và câu trả lời

| | Câu hỏi | Câu trả lời tóm tắt |
|---|---|---|
| **RQ1** | How concentrated is fraud across merchants, customers and categories, and where does it fall on the network of merchants linked by customers they share in legitimate transactions? | Rất tập trung: 5 merchant đầu giữ 59% gian lận trên 1.3% giao dịch; 1% khách đầu giữ 33% gian lận trên 0.8% giao dịch. 19 trong 44 merchant trên mạng không có gian lận và giữ 94% giao dịch; 6 merchant (11% gian lận) có quá ít khách hợp lệ nên không đặt được lên mạng. |
| **RQ2** | Which merchants occupy central or bridging positions in the network, and are these merchants more likely to have fraud? | Số liên kết và vị trí cầu nối: không có bằng chứng. Độ mạnh liên kết (tổng lift các liên kết của merchant): chỉ là gợi ý, vì chênh lệch mất đi khi đo độ mạnh liên kết theo cách khác. |
| **RQ3** | Do communities of merchants detected from shared-customer patterns differ in their fraud levels and transaction category profiles? | Có. Louvain (không dùng dữ liệu gian lận) tìm được 4 cộng đồng: trong cộng đồng Low 1/17 merchant có gian lận, ngoài Low 24/27. Xáo nhãn cộng đồng giữa các merchant cùng category chỉ 7/20,000 lần đạt được chênh lệch này. Cộng đồng chỉ trùng một phần với category. |
| Validation | Kết quả có giữ khi dựng hoặc đo mạng theo cách khác không? | 8 phép thử: 5 giữ (Held), 1 yếu đi (Weaker), 1 đổi (Changed), 1 mất (Lost); hai phép thử bất lợi đều thuộc RQ2. |

Giới hạn:
- Dữ liệu là mô phỏng.
- Mạng cho biết gian lận nằm ở đâu, không cho biết vì sao.
- 6/50 merchant (11% gian lận) nằm ngoài mạng.
- Cộng đồng nhỏ (9–17 merchant).
- Dữ liệu không cho biết khách có gian lận là nạn nhân hay kẻ gian lận.

## Dashboard

| RQ1 | RQ2 |
|---|---|
| ![RQ1](powerbi/assets/preview_rq1.png) | ![RQ2](powerbi/assets/preview_rq2.png) |
| **RQ3** | **Validation** |
| ![RQ3](powerbi/assets/preview_rq3.png) | ![Validation](powerbi/assets/preview_validation.png) |

Đây là ảnh mẫu do script vẽ bằng số liệu thật; các trang Power BI khớp với ảnh này. Cách mở hoặc dựng lại dashboard: [powerbi/README.vi.md](powerbi/README.vi.md).

## Phương pháp tóm tắt

1. **Dữ liệu.** File BankSim `bs140513_032310.csv`: 594,643 giao dịch, 4,112 khách, 50 merchant thuộc 15 category, 7,200 giao dịch gian lận (1.21%). Mỗi merchant thuộc đúng một category. Các cột dùng: customer, merchant, category, amount, fraud.
2. **Mạng.** Khách và merchant tạo thành mạng hai phía. Chiếu xuống phía merchant: hai merchant nối nhau khi có chung khách. Mạng chiếu thô gần như đầy đủ (96% cặp merchant có chung ít nhất một khách).
3. **Lọc backbone.** Chỉ giữ cặp có số khách chung nhiều hơn mức ngẫu nhiên một cách có ý nghĩa: kiểm định hypergeometric một phía, hiệu chỉnh Bonferroni (α = 0.01 / 1,225 cặp), lift > 1, trọng số cạnh = lift.
4. **Không rò rỉ.** Mạng dùng cho mọi kết quả (`H0`, 44 merchant, 205 liên kết) dựng **chỉ từ giao dịch hợp lệ**. Nếu dựng từ mọi giao dịch, 143/344 liên kết (42%) mất đi khi bỏ giao dịch gian lận, nên dùng mạng đó để giải thích gian lận là lập luận vòng tròn.
5. **RQ2.** Degree, weighted degree (độ mạnh liên kết) và betweenness trên `H0`. Biến kết quả: merchant có gian lận hay không. Kiểm định: tương quan hạng riêng phần kiểm soát số giao dịch hợp lệ, Bonferroni 0.05/3, p hoán vị.
6. **RQ3.** Louvain (seed 0) trên `H0`; cộng đồng được đặt tên sau, theo trung vị tỷ lệ gian lận (Low, Mild, High-A, High-B). Kiểm định:
   - hồi quy có kiểm soát quy mô và số tiền, hoán vị Freedman–Lane;
   - xáo nhãn trong cùng category và trong cùng nhóm quy mô;
   - đo mức trùng với category.
7. **Validation.** Nới ngưỡng liên kết, mạng chỉ từ khách chưa từng có gian lận, trọng số liên kết khác (Jaccard, −log p), 50 lần khởi tạo ngẫu nhiên, bỏ merchant lớn nhất của mỗi cộng đồng.

Mọi con số chính trong notebook đều có `assert`, nên lần chạy sẽ dừng nếu một kết quả thay đổi.

## Cấu trúc repo

```
├── README.md, README.vi.md
├── requirements.txt            thư viện Python (phiên bản đã dùng để ra kết quả)
├── reproduce.py                chạy toàn bộ và so kết quả với checksums.sha256
├── checksums.sha256            SHA-256 của mọi file kết quả
├── main.ipynb                  toàn bộ phân tích (phần 0–12), tiếng Anh
├── data/
│   ├── download_data.py        tải file BankSim và kiểm tra SHA-256
│   └── raw/                    bs140513_032310.csv (không đưa lên git; khoảng 48 MB)
├── outputs/
│   ├── tables/                 mọi CSV notebook ghi ra
│   └── figures/                mọi PNG của notebook và của script hình paper
├── powerbi/
│   ├── README.md, README.vi.md cách mở hoặc dựng lại dashboard
│   ├── BankSim_dashboard.pbix  dashboard đúng như đã dựng
│   ├── pbip/                   cùng dashboard ở dạng dự án Power BI (văn bản)
│   ├── scripts/                script sinh tài sản (ảnh nền, ảnh mạng, CSV dashboard, measure) và make_pbip.py
│   ├── assets/  data/  measures/
└── paper/
    └── make_fig_*.py           hình của paper (ghi vào outputs/figures/)
```

Ô đầu tiên của notebook có mục lục: phần nào ghi ra file nào.

## Tái lập kết quả

Cần:
- Python 3.14 (3.11 trở lên chắc cũng chạy được);
- khoảng 5 phút;
- mạng internet để tải dữ liệu.

Script dashboard dùng font Segoe UI của Windows. Trên hệ điều hành khác, đặt biến `BANKSIM_FONT_DIR` trỏ tới thư mục chứa `segoeui.ttf`, `seguisb.ttf`, `segoeuib.ttf`, `segoeuii.ttf`.

```bash
git clone [<repo này>](https://github.com/adcc17/Customer-Merchant-Network-Analysis-of-BankSim-Transactions)
cd <thư mục repo>
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python reproduce.py
```

`reproduce.py` lần lượt:
1. tải dữ liệu và kiểm tra SHA-256;
2. chạy notebook;
3. chạy bốn script tài sản dashboard, script dự án Power BI và hai script hình paper;
4. so mọi file kết quả với `checksums.sha256` và in ra các file khác.

Muốn tự chạy từng bước:

```bash
python data/download_data.py
PYTHONHASHSEED=0 jupyter nbconvert --to notebook --execute --inplace main.ipynb    # PowerShell: $env:PYTHONHASHSEED=0
python powerbi/scripts/make_rq1_assets.py
python powerbi/scripts/make_rq2_assets.py
python powerbi/scripts/make_rq3_assets.py
python powerbi/scripts/make_validation_assets.py
python powerbi/scripts/make_pbip.py
python paper/make_fig_rq1_concentration.py
python paper/make_fig_rq3_communities.py
```

**Về tái lập chính xác**
- Mọi bước ngẫu nhiên dùng seed cố định (Louvain, layout, bootstrap, hoán vị).
- `PYTHONHASHSEED=0` cố định thứ tự duyệt `set` của Python. Chỉ một file phụ thuộc vào nó: `cluster_validation.csv`, với hash seed khác thì trung bình mô hình null lệch ở chữ số thứ 15–16.
- Với phiên bản networkx khác, cách chia Louvain hoặc layout có thể đổi; `requirements.txt` ghi đúng phiên bản đã dùng.
- Ảnh có thể lệch vài điểm ảnh khi khác phiên bản matplotlib, Pillow hoặc font; các bảng phải trùng hoàn toàn.

## Nguồn dữ liệu

Dữ liệu thanh toán mô phỏng BankSim, file `bs140513_032310.csv` tại <https://github.com/prinz-nussknacker/banksim1> (SHA-256 `ae8a3ec9…1187daa`, notebook có kiểm tra). BankSim được mô tả trong: E. A. Lopez-Rojas và S. Axelsson, "BankSim: A bank payments simulator for fraud detection research," *26th European Modeling and Simulation Symposium (EMSS)*, 2014.

Vì dữ liệu là mô phỏng, kết quả cho thấy phương pháp tìm được gì trên BankSim, không chứng minh gian lận ngoài thực tế diễn ra như vậy.

## Paper và slide
Paper (định dạng IEEE) và slide trình bày sẽ được thêm vào repo sau.
