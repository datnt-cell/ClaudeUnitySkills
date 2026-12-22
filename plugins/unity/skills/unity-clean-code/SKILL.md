---
name: unity-clean-code
description: Refactor một file / class C# Unity theo sách Clean Code (Robert C. Martin) - chương 14 Successive Refinement, 15 JUnit Internals, 16 Refactoring SerialDate, 17 Smells and Heuristics - mà KHÔNG đổi hành vi. Gồm quy trình đọc-phê-bình → lưới an toàn → refactor từng bước nhỏ, bảng smell (C/E/F/G/N/T) kèm ví dụ C#/Unity, bẫy riêng của Unity (null giả, SerializeField, Odin Button, UnityEvent gọi theo tên). Dùng khi user nói "áp dụng clean code", "tối ưu lại theo clean code", "refactor file này", "successive refinement", "JUnit internals", "refactoring SerialDate", "smells and heuristics", "dọn code cho sạch", "code smell", "làm sạch class này".
license: MIT
---

# Refactor theo Clean Code (C# / Unity)

Mục tiêu: **code dễ đọc hơn, hành vi giữ nguyên 100%**. Refactor không phải viết lại, không phải sửa bug, không phải
thêm tính năng. Thấy bug trong lúc refactor ⇒ **ghi lại và báo**, không sửa lẫn vào cùng lượt.

Nguồn: Clean Code ch.14–17. Bốn chương này nói cùng một ý theo 4 góc:

| Chương | Bài học cốt lõi | Áp vào việc |
|---|---|---|
| 14 Successive Refinement | Code sạch không viết một lần mà **tinh chỉnh dần**. Mỗi bước nhỏ, sau mỗi bước code vẫn chạy. Đừng "làm lớn" rồi sửa cả cục | Chia refactor thành nhiều bước, mỗi bước compile được |
| 15 JUnit Internals | Kể cả code tốt vẫn còn chỗ dọn: **đóng gói điều kiện**, bỏ điều kiện phủ định, đặt tên nói đúng ý, bỏ tiền tố thừa, sắp thứ tự hàm theo luồng đọc | Danh sách thao tác nhỏ cụ thể |
| 16 Refactoring SerialDate | Trình tự: **đọc & phê bình trước → có lưới test → "làm cho chạy" → "làm cho đúng"**. Bỏ dead code, comment lỗi thời, chuyển trách nhiệm về đúng chỗ | Quy trình tổng (§1) |
| 17 Smells and Heuristics | Catalog mùi: Comments (C), Environment (E), Functions (F), General (G), Names (N), Tests (T) | Checklist soát (§3) |

Nguyên tắc Hướng Đạo (Boy Scout Rule): để lại code sạch hơn lúc nhận — nhưng **chỉ trong phạm vi file được giao**.

---

## 1. Quy trình (SerialDate + Successive Refinement)

### Bước 0 — Nạp luật dự án trước khi đọc code

- Dự án có skill convention ⇒ load trước. **Convention dự án thắng sách**
  khi hai bên lệch (vd sách thích braces mọi `if`, dự án bỏ braces cho thân 1 câu lệnh ⇒ theo dự án).
- Đọc CLAUDE.md / `lessons.md` của module chứa file.
- `git status` + `git log -3` file đó: file đang có thay đổi chưa commit của người khác ⇒ hỏi trước khi đụng.

### Bước 1 — Đọc & phê bình (chưa sửa gì)

Đọc hết file, lập **bảng smell** (mã smell · dòng · mô tả · cách sửa · rủi ro). Đây là phần "First, Make It Work →
Then Make It Right" của SerialDate: biết hết vấn đề rồi mới đụng.

### Bước 2 — Vẽ biên an toàn

Tìm **mọi chỗ gọi từ ngoài** trước khi đổi bất cứ gì public:

- Lấy danh sách file tham chiếu class: `grep -rl --include=*.cs "\bTenClass\b" Assets` (lọc đúng module, đừng grep cả
  `Assets` theo từng tên member — chậm và trùng tên với module khác).
- Grep từng member public trong **danh sách file đó** (`xargs -0 grep -lw`).
- Grep **prefab / scene YAML** cho method gọi theo tên: `m_MethodName: TenHam` (UnityEvent, Button onClick),
  Animation Event (`functionName:` trong `.anim`), `SendMessage("...")`, `Invoke("...")`, `nameof` ở file khác.
- Grep **docs** của module cho tên hàm sắp đổi (`Docs/<module>/`) — đổi tên thì sửa doc theo cùng lượt.
- Có test (EditMode / PlayMode) phủ class không? Ghi lại để chạy sau; không có thì nói rõ với user là refactor dựa trên
  đọc code + compile, chưa có test chặn hồi quy.

**Mặc định giữ nguyên chữ ký public** (tên, tham số, kiểu trả). Đổi public API chỉ khi user đồng ý — kể cả khi tên
"sai" (smell N), đưa vào mục "đề xuất, chưa làm".

### Bước 3 — Refactor từng bước nhỏ (Successive Refinement)

Thứ tự gợi ý — mỗi nhóm là 1 bước, xong bước nào kiểm compile được thì làm tiếp:

1. **Dọn comment** (C1–C5): xoá comment lỗi thời / gạch `~~...~~` lịch sử đã có trong decision/doc, chuyển comment đặt
   sai chỗ về đúng hàm. Giữ comment "vì sao" + trích nguồn spec.
2. **Sắp lại thứ tự thành viên** (G10, G31 + convention A4): property lên đầu, static cạnh nhau, hàm gọi đứng trên
   hàm bị gọi (Stepdown Rule), property private nằm giữa private method ⇒ kéo về khu property.
3. **Gộp trùng lặp** (G5): khối lặp ≥ 2 lần ⇒ hàm riêng. Mẫu Unity hay gặp: despawn + gán null, đồng bộ view ở cả
   `Tick` lẫn `Refresh`, cặp guard `if (x == null) return;` lặp ở nhiều handler.
4. **Đóng gói điều kiện** (G28, JUnit): `if (Service == null || !IsUnlocked || Waiter == null)` ⇒
   `if (!CanWork) return;` với `private bool CanWork => ...`. Tránh phủ định (G29): `IsProducing` thay `IsNotBlocked`.
5. **Tách hàm làm nhiều việc** (G30, G34 một tầng trừu tượng): `Tick` vừa đồng bộ UI vừa chạy logic ⇒ `SyncXxx()` +
   `AdvanceXxx(dt)`. Hàm còn đọc như một đoạn văn cùng một tầng.
6. **Bỏ tham số cờ** (F3): `Spawn(bool atTable = false)` ⇒ `SpawnAtTable()` + `SpawnWalkingIn()` dùng chung một hàm
   lõi private nhận `Vector3`.
7. **Bỏ dead code** (G9, F4): hàm/biến không ai gọi. ⚠️ Xem §4 trước khi xoá — Unity có nhiều đường gọi vô hình.
8. **Đặt tên** (N1–N7) cho biến local / hàm private. Public ⇒ chỉ đề xuất.

Mỗi bước: đối chiếu **trước/sau từng nhánh** (đặc biệt thứ tự side effect, giá trị trả về khi null, số lần raise event).
Viết ra trong đầu bảng "nhánh → hành vi cũ → hành vi mới" cho hàm có logic số.

### Bước 4 — Kiểm

- Compile: `unity recompile --project-path <repo>`; Editor không focus có thể trả `up_to_date` mà chưa nạp ⇒ xác nhận
  bằng `unity command script eval` (reflection hỏi method mới đã có chưa).
- Có test phủ ⇒ chạy test đó. User không muốn Play/screenshot dài ⇒ dừng ở compile + test.
- `git diff --ignore-cr-at-eol --stat` — chỉ file mình định đụng. Giữ CRLF nếu file gốc CRLF.

### Bước 5 — Báo cáo

Bảng: smell (mã sách) · chỗ · đã sửa gì. Tách riêng 3 mục: **đã làm** · **đề xuất chưa làm** (đổi public API, cần
user chốt) · **nghi bug thấy được** (không sửa). Không tuyên bố "chạy đúng" nếu chỉ mới compile.

---

## 1b. Bài học từ demo `Args` (ch.14, sách tr.193–250)

Demo: bộ parse tham số dòng lệnh `Args`. Bản boolean-only gọn; thêm String + int thì thành "festering pile"
(chục field, map riêng cho từng kiểu, `if-else` theo kiểu, try-catch rải rác). Tác giả dừng thêm tính năng, refactor
qua hàng trăm bước nhỏ tới `ArgumentMarshaler` đa hình, rồi thêm kiểu `double` để chứng minh thiết kế mới.

| Kỹ thuật | Trong sách | Áp vào Unity C# |
|---|---|---|
| **Biết lúc phải dừng** | Thấy mỗi kiểu mới phải sửa **3 chỗ rải rác** (parse schema, parse giá trị, `getXxx`) ⇒ "nhiều thứ cùng bộ hàm giống nhau = một class". Dừng trước khi thêm 2 kiểu nữa | Thêm 1 tính năng mà phải sửa ≥ 3 chỗ cùng một mẫu ⇒ đề xuất refactor trước, đừng chồng thêm |
| **Chụp mốc test trước** | "Test vẫn fail **y như cũ** nên tôi chắc chưa thêm lỗi mới" — có mốc mới so được | Chạy test phủ class **trước** khi sửa, ghi pass/fail làm mốc |
| **Bước siêu nhỏ, hệ thống luôn chạy** | Mỗi thay đổi giữ test pass; vỡ test thì sửa cho xanh **ngay**, không đi bước kế | Mỗi bước phải compile được; lỗi compile/test thì dừng sửa ngay |
| **Bước đầu không thể vỡ** | Thêm khung `ArgumentMarshaler` rỗng vào cuối file | Thêm helper/property mới trước, chưa ai gọi |
| **Mở rộng → chuyển → thu hẹp** | Thêm map `marshalers` **song song** 3 map cũ, chuyển từng hàm sang map mới, cuối cùng mới xoá map cũ | Thêm hàm mới cạnh hàm cũ, chuyển từng chỗ gọi, xoá hàm cũ sau cùng |
| **Kéo lên rồi đẩy xuống** | Dồn hết logic marshal vào base class trước, rồi đẩy dần xuống từng class con | Gom logic trùng về một chỗ trước, rồi mới chia lại đúng trách nhiệm |
| **Chấp nhận giàn giáo tạm** | "Thêm vào rồi gỡ ra là chuyện thường — refactor như giải Rubik, mỗi bước mở đường cho bước sau" | Code trung gian xấu tạm thời được, miễn cuối lượt đã gỡ |
| **Thiết kế theo đích** | Truyền iterator vào `setBoolean` dù nó không dùng, vì String/int cần ⇒ cùng một chữ ký trừu tượng | Hàm dùng chung có thể nhận tham số một nhánh chưa cần |
| **Inline khi hàm hết việc** | `isBooleanArg`, 3 hàm `parseXxx` mỏng dần ⇒ inline rồi xoá | Sau khi gom, hàm còn 1 dòng forward ⇒ inline |
| **Đa hình thay type-case** [G23] | `if-else` theo kiểu trong `setArgument` ⇒ `m.set(iterator)` | `switch`/`if` theo enum lặp ở ≥ 2 chỗ ⇒ interface / strategy |
| **Giảm tham số** [F1] | Truyền 2 field (`args`, `currentArg`) ⇒ đổi thành 1 `Iterator` | Gom tham số đi cùng nhau thành 1 object |
| **Chạy MỌI bộ test** | Unit test pass nhưng FitNesse bắt lỗi (`getBoolean` trên arg không phải boolean phải trả `false`) ⇒ thêm unit test gọi toàn bộ FitNesse | Hành vi có thể chỉ được giữ bởi PlayMode test / test scene; chạy cả hai |
| **Chứng minh bằng tính năng mới** | Thêm `double`: viết test trước, chỉ sửa vài chỗ cô lập | Báo cáo nêu: nay thêm X chỉ cần sửa chỗ nào |
| **Phân vùng = thiết kế tốt** | Phần lớn thay đổi là **xoá**: code lỗi chuyển sang `ArgsException`, mỗi marshaler một file | Tách theo trách nhiệm, ưu tiên xoá/di chuyển hơn viết mới |
| **Thoả hiệp có ghi rõ** | `errorMessage` đặt trong `ArgsException` vi phạm SRP một phần, ghi rõ là thoả hiệp | Chỗ cố ý chưa sạch thì nêu lý do trong báo cáo |

Kết chương: *"Code chạy được chưa đủ… bẩn 5 phút trước thì dọn ngay bây giờ rất dễ. Đừng để mục bắt đầu."*

Hai chỗ vướng khi áp vào Unity:
- Sách đòi chạy test giữa **mỗi** bước; ở Unity mỗi lần recompile mất 10–30 s, PlayMode test lâu hơn. Gom thành
  khoảng 5–8 bước có nghĩa, mỗi bước recompile; test chạy ở mốc đầu + cuối (+ giữa nếu bước rủi ro).
- PlayMode test chạy lâu ⇒ hỏi user trước khi chạy; user chỉ cần recompile thì dừng ở đó và nói rõ là chưa chạy test.

---

## 2. Thao tác JUnit Internals — mẫu C#

```csharp
// Trước: điều kiện lộ ra, phủ định, đọc phải dịch
if (Service == null || !IsUnlocked || Waiter == null)
    return;
if (Service.IsBossDefeated)
    return;
if (Service.HasUnclaimedCycle(stationId))
    return;

// Sau: đóng gói, đọc như câu
if (!CanWork)
    return;

SyncManager();

if (IsProducing)
    AdvanceProduction(deltaTime);
```

```csharp
// Trước: cờ bool chọn nhánh
private void SpawnFighter(bool atTable = false) { ... }

// Sau: hai tên nói rõ ý, dùng chung lõi
private void SpawnFighterAtTable() { ... }
private void SpawnFighterAtSpawnPoint() { ... }
private bool TrySpawnFighter(Vector3 position) { ... }
```

```csharp
// Trước: cùng công thức ở Tick và Debug
cycleTimer += deltaTime;
pendingCycles += deltaTime / cycleTime;

// Sau: 1 nguồn
private void AccumulateTime(float seconds, float cycleTime) { ... }
```

---

## 3. Checklist smell (ch.17) — bản rút gọn cho C# Unity

### Comments
| Mã | Mùi | Cách nhận |
|---|---|---|
| C1 | Thông tin không đúng chỗ | Lịch sử thay đổi, ai chốt ngày nào dài dòng ⇒ để ở decision/doc, comment chỉ giữ 1 dòng + link |
| C2 | Comment lỗi thời | `~~...~~` gạch ngang, "trước dùng X" trong code; comment mô tả hàm khác (đặt sai chỗ) |
| C3 | Comment thừa | Comment nói lại đúng tên hàm |
| C5 | Code bị comment-out | Xoá (git giữ lịch sử) — **trừ** log lỗi ở đường đọc save (nếu convention dự án yêu cầu giữ) |

### Functions
| Mã | Mùi |
|---|---|
| F1 | Quá nhiều tham số (> 3) ⇒ gom struct |
| F2 | Tham số `out` lạm dụng — ⚠️ pattern `TryXxx(out msg)` theo convention dự án thì giữ |
| F3 | Tham số cờ `bool` ⇒ tách 2 hàm |
| F4 | Hàm chết |

### General
| Mã | Mùi | Gợi ý |
|---|---|---|
| G5 | Trùng lặp | Hàm riêng / property / bảng |
| G6 | Code sai tầng trừu tượng | Gọi `Service.X()` thẳng trong khi đã có property `X` ⇒ dùng property |
| G9 | Dead code | Xem §4 trước khi xoá |
| G10 | Tách dọc (vertical separation) | Biến/hàm private khai báo gần nơi dùng; property private không nằm lẫn giữa method |
| G11 | Không nhất quán | Cùng việc mà chỗ dùng `!= null ?`, chỗ dùng `?.` ⇒ chọn một |
| G16 | Ý đồ bị che | Biểu thức dài một dòng ⇒ tách biến giải thích (G19) |
| G19 | Thiếu biến giải thích | `var awayFromBoss = ...` |
| G23 | if/else thay vì đa hình | Chỉ khi ≥ 3 nhánh lặp ở nhiều nơi |
| G25 | Số ma thuật | Số gameplay ⇒ config; số Editor/gizmo thì `const` |
| G28 | Điều kiện không đóng gói | `private bool CanXxx =>` |
| G29 | Điều kiện phủ định | Đặt tên dương |
| G30 | Hàm làm > 1 việc | Tách |
| G31 | Ẩn ràng buộc thời gian | Thứ tự gọi bắt buộc ⇒ hàm trả giá trị cho hàm sau |
| G34 | Trộn tầng trừu tượng | Hàm cấp cao chỉ gọi hàm, không lẫn chi tiết `localPosition.y` |
| G36 | Chuỗi gọi dài (Demeter) | `a.B.C.D()` ⇒ hỏi `a` trực tiếp |

### Names
| Mã | Mùi |
|---|---|
| N1 | Tên không mô tả |
| N4 | Tên mơ hồ (`Refresh`, `Handle`, `Data`) |
| N7 | Tên không nói side effect (`GetX` mà lại spawn) |

### Tests
| Mã | Mùi |
|---|---|
| T1 | Thiếu test ⇒ ghi vào báo cáo, đề xuất test, không tự viết nếu user không yêu cầu |
| T5 | Không test biên (null service, cycleTime = 0) |

---

## 4. Bẫy riêng của Unity — đọc trước khi xoá / đổi

- **Null giả của `UnityEngine.Object`**: `?.` và `??` **bỏ qua** toán tử `==` overload ⇒ object đã Destroy vẫn "khác
  null". Chỉ dùng `?.`/`??`/`??=` với class C# thuần (service, blueprint). Với MonoBehaviour / GameObject /
  Transform giữ `!= null`.
- **`[SerializeField]` đổi tên = mất giá trị Inspector** trên mọi prefab/scene. Bắt buộc đổi thì kèm
  `[FormerlySerializedAs("tenCu")]`. Mặc định **không đổi tên field serialize**. Đổi initializer cũng không tới prefab đã
  có (phải sửa YAML).
- **Field serialize vào save** (class `XxxData`) — không đổi tên, đổi là mất save.
- **Hàm trông như chết nhưng không chết**: Unity message (`Awake`, `OnEnable`, `OnDrawGizmos`, `OnValidate`…), Odin
  `[Button]`, `[ContextMenu]`, UnityEvent trong prefab (`m_MethodName`), Animation Event, `SendMessage`, `Invoke`,
  reflection trong test / tool Editor, method gọi từ `script eval`.
- **Event listener**: `AddListener` ↔ `RemoveListener` phải còn cân sau refactor. Event bus có nhiều overload (handler
  có / không tham số) thì đổi chữ ký handler có thể làm handler câm mà vẫn compile.
- **Thứ tự lifecycle**: chuyển code giữa `Awake`/`OnEnable`/`Start` đổi hành vi (service chưa resolve, listener đăng ký
  muộn). Đừng di chuyển nếu không chắc.
- **Overload cast** như `Register((IUpdatable)this)` có thể cần để chọn đúng overload — đừng bỏ cast "thừa".
- **Static registry** (`Dictionary<int, X>` đăng ký ở `OnEnable`): giữ điều kiện "chỉ gỡ nếu đúng là mình".
- **`#if UNITY_EDITOR`**: code Editor (Gizmos, `UnityEditor.Handles`) phải ở trong khối này sau khi dời chỗ.
- **Partial class / region**: giữ `#region` theo convention (2 dòng trắng trước/sau).

---

## 5. Luật dự án

- Đọc convention, `.editorconfig` và CLAUDE.md của dự án; sửa file cũ theo style **chính file đó**, không reformat
  hàng loạt, giữ kiểu xuống dòng của file gốc.
- Refactor đụng tới hành vi mô tả trong tài liệu thiết kế / decision ⇒ **dừng, đưa 2 phương án** cho user chọn.
- Không sửa code bên thứ ba hay thư mục ngoài phạm vi được giao.
- Doc nhắc tên hàm bị đổi ⇒ sửa doc cùng lượt.
- Chỉ commit khi user yêu cầu.
