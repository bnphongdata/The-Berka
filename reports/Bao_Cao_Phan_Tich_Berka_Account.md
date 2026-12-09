# Báo Cáo Phân Tích Dữ Liệu Tài Khoản Ngân Hàng — The Berka (`account.csv`)

**Tác giả:** Bùi Nhất Phong (`bnphongdata`)  
**Phạm vi dữ liệu:** `account.csv` — 4.500 tài khoản, 77 quận/huyện (`district_id` 1–77), giai đoạn `1993-01-01` đến `1997-12-29` (60 tháng).

---

## 1. Tóm Tắt Điều Hành (Executive Summary)

Thư mục dự án hiện chỉ chứa bảng danh mục tài khoản gốc **`account.csv`** (155 KB, 4.500 dòng, không kèm các bảng giao dịch, khoản vay hay khách hàng khác của bộ dữ liệu Berka). Vì đây là dữ liệu danh mục ở quy mô gọn nhẹ (Tier A), toàn bộ quy trình kiểm tra chất lượng, thống kê suy luận và pháp y dữ liệu (data forensics) được thực hiện trực tiếp bằng Python, DuckDB và SciPy/Statsmodels.

4 phát hiện trọng tâm từ dữ liệu:

1. **Ba lần đổi chiều đột ngột đúng ngày đầu năm (`1994`, `1996`, `1997`):** Số tài khoản mở mới sụt **-61,46%** năm 1994 (`1.139` xuống `439`), bật tăng **+106,20%** năm 1996 (`661` lên `1.363`), rồi giảm **-34,12%** năm 1997 (`898`). Kiểm định Kruskal-Wallis cho thấy khác biệt giữa các năm cực kỳ rõ rệt (`p = 7,64e-11`), trong khi tính mùa vụ theo 12 tháng trong năm gần như bằng 0 (`p = 1,00`).
2. **Tập trung địa lý cực lệch về Quận 1 (`district_id = 1`):** Quận 1 nắm giữ **554 tài khoản (12,31%)**, gấp **11,5 lần** mức trung vị toàn hệ thống (`48` tài khoản/quận, IQR `42–53`, độ lệch Skewness = `7,43`). Bảy quận dẫn đầu đều vượt ngưỡng bất thường MAD (`|M| > 3,5`), riêng top 4 quận chiếm **21,53%** tổng tài khoản.
3. **Ngưỡng cấu trúc ẩn tại `account_id = 4.000`:** Từ ID `1` đến `4.000`, mật độ lấp đầy dải số đạt **95,08%** (`3.803 / 4.000`). Từ ID `4.001` đến `11.382`, mật độ rơi xuống còn **9,44%** (`697` tài khoản). Nhóm ID `> 4.000` chọn sao kê ngoài chu kỳ tháng (hàng tuần hoặc theo giao dịch) cao gấp **2,66 lần** nhóm `<= 4.000` (**15,64%** so với **5,89%**, chênh **+9,75 điểm %**, `p = 1,59e-19`).
4. **Dấu vết sinh dữ liệu nhân tạo trong lịch mở tài khoản:** Không có bất kỳ tài khoản nào mở vào ngày `31` (`0` dòng) hay ngày `29/02` (`0` dòng); ngày `30` chỉ xuất hiện ở các tháng có 31 ngày (`76` dòng); trong khi **ngày 8 tăng vọt lên 302 tài khoản** — gấp đôi mức trung vị `146` của các ngày khác (`MAD Z = 8,77`). Ngoài ra, lượng mở mới chia đều cả 7 ngày trong tuần kể cả Thứ Bảy (`636`) và Chủ Nhật (`652`) (`χ² = 3,31`, `p = 0,77`).

---

## 2. Bảng Chỉ Số & Kiểm Toán Dữ Liệu

| Chỉ số / Nhóm | Giá trị đã đối soát | Khoảng tin cậy / Ghi chú thống kê |
|---|---:|---|
| Tổng số tài khoản (`account_id` duy nhất) | **4.500** | Trùng khớp 100% với tệp gốc; `0` giá trị thiếu, `0` dòng trùng |
| Số quận/huyện (`district_id`) | **77** | Đủ liên tục từ `1` đến `77` |
| Sao kê hàng tháng (`POPLATEK MESICNE`) | **4.167 (92,60%)** | Wilson 95% CI: `91,80% – 93,33%` |
| Sao kê hàng tuần (`POPLATEK TYDNE`) | **240 (5,33%)** | Wilson 95% CI: `4,71% – 6,03%` |
| Sao kê theo giao dịch (`POPLATEK PO OBRATU`) | **93 (2,07%)** | Wilson 95% CI: `1,69% – 2,53%` |
| Trung vị số tài khoản / quận | **48** | IQR `42 – 53` (11); Trung bình `58,44`; Skewness `7,43`; Gini `0,2431` |
| Nhóm `account_id <= 4.000` | **3.803 (84,51%)** | Lấp đầy `95,08%` dải ID; sao kê ngoài tháng: **5,89%** (`224/3.803`) |
| Nhóm `account_id > 4.000` | **697 (15,49%)** | Lấp đầy `9,44%` dải ID; sao kê ngoài tháng: **15,64%** (`109/697`) |

---

## 3. Phân Tích Chi Tiết Theo Trục Dữ Liệu

### 3.1. Xu hướng mở mới theo thời gian (1993–1997)

![Biến động mở tài khoản mới theo tháng qua 5 năm 1993-1997](figures/01_monthly_acquisition_regimes.png)

| Năm | Tổng mở mới | Tỷ trọng | Tăng trưởng YoY | Trung bình / tháng | Trung vị / tháng (IQR) | Biên độ (Min–Max) |
|---:|---:|---:|---:|---:|---:|---:|
| 1993 | 1.139 | 25,31% | — | 94,92 | 97,0 (12,0) | 75 – 115 |
| 1994 | 439 | 9,76% | -61,46% | 36,58 | 35,0 (8,5) | 24 – 55 |
| 1995 | 661 | 14,69% | +50,57% | 55,08 | 54,5 (11,5) | 44 – 65 |
| 1996 | 1.363 | 30,29% | +106,20% | 113,58 | 110,5 (18,75) | 91 – 137 |
| 1997 | 898 | 19,96% | -34,12% | 74,83 | 78,5 (16,5) | 62 – 83 |

- Cả 3 điểm gãy lớn nhất (`1993→1994`, `1995→1996`, `1996→1997`) đều có hệ số hiệu ứng Cliff's Delta tuyệt đối bằng **`±1,0`** (`p < 4e-5`), nghĩa là phân phối 12 tháng của hai năm liên tiếp **không hề giao nhau**.
- Phân rã STL (chu kỳ 12 tháng) cho thấy **xu hướng dài hạn (Trend) giải thích 51,63%** phương sai tổng, còn biến động mùa vụ theo tháng trong năm không có ý nghĩa thống kê (`Kruskal-Wallis p = 1,00`).

### 3.2. Phân bố địa lý & Mức độ tập trung theo quận

![Mức độ tập trung tài khoản theo quận và đường cong Lorenz](figures/02_district_concentration_pareto.png)

- Do phân phối lệch phải rất mạnh (`Skewness = 7,43`), số trung bình (`58,44`) bị kéo lên bởi nhóm đầu bảng và không phản ánh đúng một quận điển hình (`Trung vị = 48`, Bootstrap 95% CI: `45 – 49`).
- **7 quận vượt ngưỡng ngoại lai MAD (`|M| > 3,5`):** Quận `1` (`554`, `M = 68,26`), Quận `70` (`152`, `M = 14,03`), Quận `74` (`135`, `M = 11,74`), Quận `54` (`128`, `M = 10,79`), Quận `64` (`92`, `M = 5,94`), Quận `72` (`88`, `M = 5,40`), Quận `68` (`83`, `M = 4,72`).
- Tuy nhiên, phần còn lại (70 quận) phân bố khá đều trong khoảng `32 – 65` tài khoản, nên chỉ số bất bình đẳng chung toàn quốc chỉ ở mức trung bình thấp (`Gini = 0,2431`; Top 20% quận nắm `37,64%` tài khoản).

### 3.3. Ngưỡng cấu trúc `account_id = 4.000` và tần suất sao kê

![So sánh mật độ ID và tỷ lệ chọn sao kê ngoài chu kỳ tháng theo ngưỡng ID 4000](figures/03_id_regime_frequency_gap.png)

- Đây là phát hiện quan trọng nhất nếu chỉ nhìn bề mặt bảng `account.csv`: `account_id` không phải số thứ tự tăng dần thuần túy theo thời gian mở (trung vị ID qua các năm 1993–1997 đều quanh `2.350–2.446`).
- Thay vào đó, dữ liệu tách làm hai chế độ rõ rệt tại mốc `4.000`: nhóm ID `> 4.000` (`697` tài khoản) có tỷ lệ dùng sao kê **hàng tuần (`11,19%`)** và **theo giao dịch (`4,45%`)** cao gấp **2,6–2,7 lần** so với nhóm `<= 4.000` (`4,26%` và `1,63%`). Kiểm định Chi-Square `3×2` cho `χ² = 81,73`, `p = 1,79e-18`, Cramér's V = `0,1331`.

### 3.4. Pháp y lịch mở tài khoản (Calendar Forensics)

![Bất thường ngày trong tháng và phân bố đồng đều ngày trong tuần](figures/04_calendar_forensics_dom_dow.png)

- **Dồn ngày cuối tháng về ngày 8:** Ngày 8 có `302` tài khoản (`MAD Z = 8,77`), cao hơn mức nền `146` đúng khoảng `~156` dòng — xấp xỉ tổng lượng ngày `31` bị thiếu ở 35 tháng 31 ngày, ngày `30` bị thiếu ở 20 tháng 30 ngày, và ngày `29/02` năm nhuận 1996.
- **Hoạt động đều 7 ngày/tuần:** Lượng tài khoản mở vào Thứ Bảy (`636`) và Chủ Nhật (`652`) ngang bằng với Thứ Hai–Thứ Sáu (`614–672`; `χ² = 3,31`, `p = 0,7688`), cho thấy trường `date` mang đặc trưng dữ liệu mô phỏng / chuẩn hóa theo lô thay vì lịch giao dịch tại quầy thực tế thập niên 1990.

### 3.5. Ghi chú chọn lọc phương pháp (Method-Fit Gate)

- **Bỏ qua Kitagawa Mix-Shift:** Cơ cấu tần suất sao kê (`92,6%` hàng tháng) gần như bất biến qua các năm (`χ² = 3,39`, `p = 0,9072`) và giữa Quận 1 với phần còn lại (`χ² = 2,24`, `p = 0,3262`), không tồn tại nghịch lý Simpson hay khoảng cách tỷ lệ cần phân rã.
- **Bỏ qua RFM / CLV / Survival:** Dữ liệu hiện có chỉ gồm bảng tài khoản tĩnh, không có lịch sử giao dịch (`trans`), thẻ (`card`), hay khoản vay (`loan`).

---

## 4. Kết Luận & Những Việc Cần Làm

1. **Bổ sung các bảng còn lại của bộ Berka trước khi làm mô hình rủi ro hoặc giá trị khách hàng:** Nếu mục tiêu là chấm điểm tín dụng, phát hiện rời bỏ hay phân khúc giá trị, cần nạp thêm `trans.csv`, `loan.csv`, `order.csv`, `disp.csv`, `client.csv` và `district.csv` để nối qua `account_id` và `district_id`.
2. **Giữ `id_regime (account_id > 4.000)` làm biến kiểm tra bắt buộc khi đối chiếu bảng `loan` / `trans`:** Khoảng nhảy mật độ và tỷ lệ sao kê ngoài chu kỳ tháng cao gấp 2,66 lần ở nhóm ID `> 4.000` cho thấy đây nhiều khả năng là phân khúc tài khoản đặc thù trong cấu trúc gốc của ngân hàng.
3. **Không dùng `opened_dom` (ngày trong tháng) hoặc thứ trong tuần làm đặc trưng hành vi:** Do ngày cuối tháng bị gộp về ngày `8` và cuối tuần mở ngang ngày thường, các mô hình dự báo hay phân tích mùa vụ chỉ nên tổng hợp ở cấp **tháng hoặc năm** và thêm biến giả theo **từng giai đoạn năm (1993–1997)**.
4. **Chuẩn hóa dữ liệu địa lý theo nhóm quy mô thay vì dùng trung bình:** Tách riêng Quận 1 (`554` tài khoản) và top ngoại lai MAD khỏi nhóm 70 quận còn lại khi thiết lập chỉ tiêu chi nhánh hoặc chuẩn so sánh vùng.
