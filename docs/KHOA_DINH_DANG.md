# Khóa định dạng bản 1.0.0 (4 trụ giống nhau)

Bản móng trụ 4 trụ giống nhau đã ổn định và được lưu ở nhánh git `ban-on-dinh-1.0.0` (không commit thêm vào
nhánh này; lấy lại đúng mã nguồn lúc đó: `git checkout ban-on-dinh-1.0.0`).

## Quy tắc khi phát triển phần mới
- Phần mới (vd móng 4 trụ có 2 loại kích thước) viết ở package / thư mục riêng, **không sửa** các file của bản
  1.0.0 (`mongtru/*.py`, `app.py`) trừ khi người dùng đã xác nhận.
- Phần mới được phép *gọi lại* (import) hàm của bản cũ. Nếu cần sửa hàm dùng chung thì phải giữ nguyên kết quả của
  bản cũ, và báo người dùng trước.
- Trước mỗi lần commit chạy `python tests/regression.py`: so dấu vân tay từng tờ bản vẽ (mọi nét, chữ, kích thước),
  bảng thép, khối lượng và công thức Excel của 12 trường hợp mẫu với `tests/golden.json`. Phải ra 0 chỗ khác.
- Chỉ chạy `python tests/regression.py --update` (ghi lại mẫu) khi người dùng đã đồng ý thay đổi định dạng cũ.
- Số phiên bản (`APP_VER`, `version_info.txt`) chỉ đổi khi người dùng yêu cầu.

## Móng 2 loại (`mongtru/lech/`)
- Phát triển theo quy tắc trên: chỉ gọi lại hàm của bản 1.0.0.
- Những chỗ đã thêm vào file của bản 1.0.0 (kết quả bản cũ không đổi, `tests/regression.py` = 0 chỗ khác):
  - `mongtru/sheet2.py`: `table_plan` bỏ qua phương án đưa bảng thống kê thép sang tờ 1 khi `g.no_s1`; ghi chú
    "BẢNG KÍCH THƯỚC TỪNG THANH XEM TỜ ..." lấy số tờ từ `g.tables_ref` (mặc định "3/3").
  - `mongtru/ui3d.py`: thông số có khoá "TYPES" thì dựng mô hình 3D móng 2 loại.
  - `app.py`: nhận dạng file Excel móng 2 loại và các nhánh của chế độ 2 loại (ô loại đang sửa, vị trí trụ, cao độ).

## Thay đổi định dạng đã được người dùng yêu cầu (cmt_TRU_LECH_1) - đã ghi lại mẫu golden
- Bu lông neo vẽ theo kích thước thật theo tỷ lệ (`view.bolt_side`).
- Chữ "LỚP TRÊN / LỚP DƯỚI" của hình thép bản đế ghi phía trên hình.
- Tag lưới thép đầu trụ chỉ vào chấm tròn (thanh lưới thấy mặt cắt).
- Excel: dự phòng thép = 0 thì không ghi chú "đã gồm dự phòng".
- Thêm tỷ lệ từng hình tờ thép (`TL_PIER`, `TL_SLAB`, `TL_11`, `TL_MESH`, 0 = tự động như cũ).

## Thay đổi định dạng theo cmt_TRU_LECH_2, _3 (người dùng yêu cầu) - đã ghi lại mẫu golden
- Bảng bố trí bu lông neo (h, t) - `model.BOLT_TABLE`; bu lông vẽ cao h, khoảng cách 2t.
- Thanh chống xoay 90° khi thép chấm nằm trong (`Geo.chair_rot`).
- Tag đai 5 và 6/7 tách riêng, dùng chung đường đứng; nút chụm tag 1, 2 ở điểm giữa 2 điểm leader; dấu xẹt xoay
  (đai bát giác) đi theo điểm leader khi kéo.
- Bảng bố trí bu lông neo cập nhật h: M36-250 = 160, M42-250 = 180 (mm).
- Thanh chống xoay (chân theo Y): giữ lưới @ đều như cũ, mỗi toạ độ (x và y như nhau, đối xứng qua tim) dời ít nhất
  để sát cạnh thanh thép lưới gần nhất (có ở cả lớp dưới và lớp trên), bỏ thanh lưới quá gần hàng thép chủ cổ móng
  (`Geo.chair_grid`, `Geo.chair_snap`). Chiều cao thân L1 tính tại đúng vị trí này, chỉ phụ thuộc max(|x|, |y|):
  số loại L1 trong bảng = số chiều cao thấy trên mặt cắt. Excel khối lượng: công thức tổng thân dùng mảng |x|, |y|
  theo vị trí này.
- Tag 5 và tag 6/7 đều đặt giữa khe hở 2 đai, xếp từ dưới lên (không đè tag 2, 4); leader ngang tag 6 di chuyển
  theo tag khi kéo.

## Phiên bản 1.1.0 (người dùng yêu cầu)
- Chỉ đổi giao diện (màu navy sậm, menu Xuất, mô tả) và số phiên bản; định dạng bản vẽ, khối lượng không đổi (`tests/regression.py` = 0 chỗ khác).

## Thay đổi theo cmt - 2 (người dùng yêu cầu) - đã ghi lại mẫu golden
- Ký hiệu mặt cắt A (phải mặt bằng tờ 1; móng 2 loại: phải / trên) dịch ra ngoài thêm 4 mm (14 -> 18 mm).
- Néo góc 90°: nhập liệu và mũi tên hướng tuyến như cũ, tên bản vẽ (khung tên, mặt bằng 1:1, IFC, Excel khối lượng) chỉ ghi "NÉO GÓC".
- Giao diện (không ảnh hưởng bản vẽ): bảng dự án nhập SL tại cột, nút ▲ ▼ đổi vị trí, xếp theo số tự nhiên; nhãn nút rút gọn kèm chú giải khi rê chuột; bỏ nút Xuất dự án ở thanh DỰ ÁN.

## Song ngữ, tên tờ thép (người dùng yêu cầu, theo bản vẽ 7.N111-47(30) song ngữ) - đã ghi lại mẫu golden
- Tên bản vẽ tờ thép (khung tên): "CHI TIẾT THÉP MÓNG CỘT ..." thay "CỐT THÉP MÓNG CỘT ..." (cả móng 2 loại). Đây là
  chỗ khác duy nhất của mẫu golden (đã kiểm: trả lại tên cũ thì `tests/regression.py` = 0 chỗ khác).
- Chế độ song ngữ (mặc định tắt, `SONGNGU`): tắt thì bản vẽ như cũ. Bật thì thêm dòng tiếng Anh (`mongtru/i18n.py`),
  tên hình 4 dòng (Việt 4 mm gạch chân, Anh 3,4 mm, TL, SCALE), tờ 1 / tờ thép chừa thêm `model.BI_DH` = 7 mm cho mỗi
  tên hình; tỷ lệ tự chọn đòi đủ chỗ thật; 2 tag đai cách 11 mm; bảng thống kê thép tờ 2 hạ 3 mm.

## Phiên bản 1.2.0 (người dùng yêu cầu)
- Chỉ làm lại giao diện (`mongtru/uikit.py`, phần dựng giao diện trong `app.py`) và số phiên bản; logic tính, khối
  lượng, bản vẽ không đổi (`tests/regression.py` = 0 chỗ khác).

## Mặt bằng 1:1: tim cố định (người dùng chọn) - không đổi mẫu golden
- Tim móng mặt bằng 1:1 trong DXF đặt cố định tại (−40; 148,5) mọi file (trước: mép phải tại x = −10, tim lệch theo cỡ móng). Block `TIM TRU` giữ quy ước (gốc 0,0, hình ở toạ độ thật, chèn tại 0,0) nhưng giống hệt nhau giữa các file -> copy nhiều móng sang 1 bản vẽ không bị tim nhảy. Các tờ in không đổi (`tests/regression.py` = 0).
