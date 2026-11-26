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

Đã áp dụng `best_config.json` (`score_thr=0.4`, `min_points=5`) để tạo `pred_B.json`: 192 hộp trên đủ 12 frame. Đã nhập vào task `D14-2A202603129-B`, job 26 tại CVAT local. Đây là pre-label, chưa phải nhãn hoàn chỉnh.

**Chờ rà đủ 12 frame, Save và xuất `ref_B.json` rồi mới đo và điền bảng.**

| Xóa | Thêm | Sửa | Chi phí |
|---:|---:|---:|---:|
| Chưa đo | Chưa đo | Chưa đo | Chưa đo |

- Loại box tốn công sửa nhất ở tập B: chờ số đo sau khi sửa nhãn.

## 5. Giới hạn

- Chỉ có 3 frame tune; kết quả leave-one-out khác nhau và tổng 37,4 không cải thiện so với cấu hình gốc. Kết quả tốt trên A có thể bị overfit.
- Model học trên KITTI, chỉ có ba lớp gốc và nhìn phía trước; các lượt xoay dùng để phủ 360°. Truck/Bus không phải lớp đã học trực tiếp, nên vẫn cần kiểm camera và hình học khi sửa nhãn VF.
- Chi phí `0,3·xóa + 1,0·thêm + 0,5·sửa` là chỉ số quy ước, không phải thời gian sửa thực đo được; giảm 8,84% chỉ số không có nghĩa tiết kiệm 8,84% số giờ.
- Bản nhãn đề xuất A có AI hỗ trợ phân tích camera/LiDAR trước khi học viên rà và Save trên CVAT. Nhãn tham chiếu vẫn có thể sai; tự kiểm còn 4 cảnh báo hình học ở s03f22, vì vậy số đo không thay thế đánh giá chất lượng nhãn độc lập.
- Chưa đánh giá kết quả B cho đến khi rà đủ 12 frame, Save và xuất `ref_B.json`.
