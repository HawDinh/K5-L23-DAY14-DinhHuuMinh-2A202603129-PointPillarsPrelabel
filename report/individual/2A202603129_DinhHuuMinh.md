# Báo cáo Day 14 — Đinh Hữu Minh — 2A202603129

- Mã học viên dùng với `--student`: `2A202603129`
- `seed_tag` trong `frames_A.txt`: `393590736f`

## 1. Dự đoán trước sweep (bước 5b)

Ghi **trước** khi chạy `scripts/pp_sweep.py`, rồi commit và push ngay (lịch sử commit là bằng chứng thời điểm viết). Không sửa phần này sau khi có kết quả.

- Tham số tôi nghĩ giảm công sửa nhiều nhất: tăng `score_thr` từ 0,1 lên khoảng 0,3. Với `min_points`, tôi muốn giữ nguyên hoặc thử tăng nhẹ lên 5 để lọc hộp nhiễu.
- Vì sao: khi rà tập A, tôi thấy khá nhiều hộp thừa nên dự đoán tăng ngưỡng độ tin cậy sẽ giảm số hộp phải xóa. Tuy nhiên, hai thay đổi này có thể làm sót thêm vật thật, đặc biệt người và xe hai bánh ở xa có ít điểm LiDAR, nên cần đối chiếu tổng chi phí sau sweep. Đây là dự đoán trước khi có kết quả sweep, chưa phải cấu hình tối ưu đã được xác nhận.

## 2. Tập A: sửa tay và tune

Nhãn tham chiếu được xuất từ CVAT sau khi học viên xác nhận đã rà và Save, gồm 57 hộp trên 3 frame. Sweep thử 15 cấu hình (`score_thr` = 0,1–0,5; `min_points` = 0, 5, 10).

| Cấu hình | Xóa | Thêm | Sửa | Chi phí |
|---|---:|---:|---:|---:|
| Gốc | 44 | 20 | 6 | 36,2 |
| `best_config.json` | 20 | 24 | 6 | 33,0 |

- Tham số đã đổi: `score_thr` từ 0,1 lên 0,4; `min_points` từ 0 lên 5. Hai cấu hình (0,4; 5) và (0,4; 10) cùng đạt chi phí 33,0. Script chọn (0,4; 5) theo thứ tự trong grid; tôi giữ cấu hình này để áp dụng tập B.
- Kết quả leave-one-out do script lab in:

```text
s02f02: cấu hình chọn {'score_thr': '0.2', 'min_points': '10'} → 7.2 (tốt nhất có thể 5.1)
s03f22: cấu hình chọn {'score_thr': '0.5', 'min_points': '5'} → 17.7 (tốt nhất có thể 13.5)
s05f44: cấu hình chọn {'score_thr': '0.2', 'min_points': '10'} → 12.5 (tốt nhất có thể 11.4)
```

- Cấu hình chưa ổn định giữa các frame: chọn trên hai frame còn lại không cho cùng tham số. Tổng chi phí trên ba frame được giữ lại trong leave-one-out là 37,4, cao hơn mức gốc 36,2. Tôi giữ cấu hình có chi phí nhỏ nhất trên toàn A theo quy trình lab, nhưng không coi đây là bằng chứng nó sẽ tốt hơn trên B.

## 3. Trước/sau (bước 8)

![So sánh cấu hình gốc và cấu hình đã tune trên s02f02](../../d14_2A202603129/compare/s02f02.jpg)

| Frame | Chi phí gốc | Chi phí đã tune |
|---|---:|---:|
| s02f02 | 8,7 | 5,1 |
| s03f22 | 14,4 | 16,3 |
| s05f44 | 13,1 | 11,6 |
| Tổng | 36,2 | 33,0 |

- Chi phí giảm 3,2 điểm, tương đương khoảng **8,84%** trên toàn tập A. Riêng s03f22 tăng chi phí, cho thấy lọc mạnh hơn không giúp trên mọi frame.
- Dự đoán mục 1 đúng một phần: tăng ngưỡng làm giảm hộp thừa, nhưng mức khoảng 0,3 chưa giảm tổng công sửa. Với `score_thr=0.3`, chi phí là 37,4 khi giữ `min_points=0`, hoặc 36,8 khi dùng `min_points=5`; cả hai đều cao hơn 36,2 của cấu hình gốc.
- Cấu hình chọn (0,4; 5) giảm 24 hộp cần xóa, tương đương 7,2 điểm, nhưng tăng 4 hộp cần thêm, tương đương 4 điểm. Số hộp cần sửa giữ ở 6, nên tổng chi phí giảm 7,2 − 4 = 3,2 điểm. Không sửa lại dự đoán ban đầu theo kết quả này.
- So sánh dùng hàm và cách vẽ của script lab, tái sử dụng raw prediction từ lượt sweep để giảm bộ nhớ và tránh suy luận lại. Đã kiểm tra raw prediction tái tạo chính xác `pred_A.json` của cả 3 frame.

## 4. Tập B

Đã áp dụng `best_config.json` (`score_thr=0.4`, `min_points=5`) để tạo `pred_B.json`: 192 hộp trên đủ 12 frame. Học viên đã gán nhãn, sau đó xuất `ref_B.json` từ task 27, job 26. Bản xuất có 138 hộp trên đủ 12 frame; hàm lab chỉ tính 137 hộp có tâm trong 50 m. Một Car ở s04f04 có tâm cách 60,78 m được giữ nguyên trong bản xuất nhưng bị loại khỏi phép đo theo quy tắc phạm vi.

| Xóa | Thêm | Sửa | Chi phí |
|---:|---:|---:|---:|
| 84 | 29 | 14 | 61,2 |

Chi phí tính bằng hàm `correction_cost` của lab từ `pred_B.json` đã lưu và `ref_B.json` vừa xuất, không chạy lại model hay tune thêm trên B: `0,3 × 84 + 1,0 × 29 + 0,5 × 14 = 61,2`.

| Frame | Nhãn trong 50 m | Xóa | Thêm | Sửa | Chi phí |
|---|---:|---:|---:|---:|---:|
| s01f02 | 25 | 7 | 8 | 2 | 11,1 |
| s01f20 | 9 | 8 | 1 | 0 | 3,4 |
| s01f35 | 6 | 8 | 2 | 1 | 4,9 |
| s02f12 | 15 | 7 | 1 | 3 | 4,6 |
| s02f27 | 9 | 8 | 1 | 0 | 3,4 |
| s02f45 | 6 | 14 | 1 | 0 | 5,2 |
| s03f01 | 12 | 5 | 3 | 2 | 5,5 |
| s03f42 | 5 | 5 | 1 | 2 | 3,5 |
| s03f58 | 9 | 11 | 3 | 2 | 7,3 |
| s04f04 | 16 | 8 | 6 | 1 | 8,9 |
| s04f27 | 15 | 2 | 0 | 0 | 0,6 |
| s04f55 | 10 | 1 | 2 | 1 | 2,8 |

- Xét từng thao tác, cần thêm 29 hộp đóng góp 29,0 điểm, nhiều hơn xóa (25,2 điểm) và sửa (7,0 điểm).
- Theo lớp, 58 hộp Car cần xóa, 4 Car cần thêm và 11 Car cần sửa, tổng đóng góp 26,9 điểm. Pedestrian cần thêm 14 hộp và xóa 4 hộp, tương ứng 15,2 điểm. Đây là thống kê từ phép ghép hộp, không phải thời gian thao tác thực tế.
- Số đo B không cho biết mức cải thiện so với cấu hình gốc trên B vì không có phép so sánh hai cấu hình trên cùng `ref_B` ở bước này. Không dùng B để chọn lại cấu hình.
- Chi tiết có thể kiểm tra trong `d14_2A202603129/evaluation_B.json`. Nhãn ngoài phạm vi và các cảnh báo hình học được ghi nhận trong `B_review_summary.json`; không tự thay nhãn người dùng sau khi xác nhận Save.

## 5. Giới hạn

- Chỉ có 3 frame tune; kết quả leave-one-out khác nhau và tổng 37,4 không cải thiện so với cấu hình gốc. Kết quả tốt trên A có thể bị overfit.
- Model học trên KITTI, chỉ có ba lớp gốc và nhìn phía trước; các lượt xoay dùng để phủ 360°. Truck/Bus không phải lớp đã học trực tiếp, nên vẫn cần kiểm camera và hình học khi sửa nhãn VF.
- Chi phí `0,3·xóa + 1,0·thêm + 0,5·sửa` là chỉ số quy ước, không phải thời gian sửa thực đo được; giảm 8,84% chỉ số không có nghĩa tiết kiệm 8,84% số giờ.
- Nhãn tham chiếu tập A được tạo bằng cách rà và chỉnh sửa pre-label của PointPillars trên CVAT, đối chiếu ảnh camera và đám mây điểm LiDAR. Sau khi lưu, bước tự kiểm vẫn ghi nhận 4 cảnh báo hình học ở s03f22. Các cảnh báo cần được kiểm tra thêm; số đo chi phí sửa không thay thế đánh giá chất lượng nhãn độc lập.
- Nhãn tham chiếu tập B được tạo bằng cách rà và chỉnh sửa pre-label của PointPillars trên CVAT, đối chiếu ảnh camera và đám mây điểm LiDAR. Sau khi lưu, Còn 11 cảnh báo hình học tự động trên bản xuất B; chúng có thể do ít điểm, mặt nền hoặc vật bên cạnh, và không được coi là chứng nhận chất lượng. Không dùng nhãn Labels-VF của coach.
