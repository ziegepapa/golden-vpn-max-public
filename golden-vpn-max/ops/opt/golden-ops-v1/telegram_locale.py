"""Finite Telegram presentation translations. Never translate protocol data, credentials, URLs,
callback_data, copy_text, or the preformatted public parameter block."""
import os,re
from pathlib import Path
from safeio import read
LANGUAGE=Path('/opt/golden-ops-v1/telegram-language')
LANGUAGES=('en','vi','de')
TRANSLATIONS = {
 "🟢 Máy chủ hoạt động tốt": [
  "🟢 Server is healthy",
  "🟢 Server ist in Ordnung"
 ],
 "🔴 Máy chủ có lỗi cần kiểm tra": [
  "🔴 Server needs attention",
  "🔴 Server muss geprüft werden"
 ],
 "🟡 Máy chủ cần chú ý": [
  "🟡 Server needs review",
  "🟡 Server erfordert Aufmerksamkeit"
 ],
 "⚪ Chưa xác minh đầy đủ": [
  "⚪ Not fully verified",
  "⚪ Nicht vollständig bestätigt"
 ],
 "Dữ liệu Telegram": [
  "Telegram data",
  "Telegram-Daten"
 ],
 "Chưa có snapshot hợp lệ.": [
  "No valid snapshot yet.",
  "Noch kein gültiger Snapshot."
 ],
 "Chờ snapshot mới hoặc kiểm tra lịch snapshot qua Termius.": [
  "Wait for a new snapshot or check its schedule via SSH.",
  "Auf neuen Snapshot warten oder dessen Zeitplan per SSH prüfen."
 ],
 "Dịch vụ WireGuard": [
  "WireGuard service",
  "WireGuard-Dienst"
 ],
 "Kết nối VPN có thể gián đoạn.": [
  "VPN connectivity may be interrupted.",
  "VPN-Verbindung kann unterbrochen sein."
 ],
 "Kiểm tra wg0 qua Termius; giữ nguyên khóa.": [
  "Check wg0 via SSH; preserve keys.",
  "wg0 per SSH prüfen; Schlüssel beibehalten."
 ],
 "Kiểm tra WireGuard": [
  "WireGuard check",
  "WireGuard-Prüfung"
 ],
 "VPN có thể không kết nối được.": [
  "VPN may not connect.",
  "VPN-Verbindung möglicherweise nicht verfügbar."
 ],
 "Kiểm tra wg0 và cổng VPN qua Termius.": [
  "Check wg0 and the VPN port via SSH.",
  "wg0 und VPN-Port per SSH prüfen."
 ],
 "Dịch vụ tường lửa": [
  "Firewall service",
  "Firewall-Dienst"
 ],
 "Giới hạn truy cập có thể chưa hoạt động.": [
  "Access restrictions may not be working.",
  "Zugriffsbeschränkungen funktionieren möglicherweise nicht."
 ],
 "Kiểm tra firewall qua Termius; không tự xóa rule.": [
  "Check the firewall via SSH; do not delete rules automatically.",
  "Firewall per SSH prüfen; Regeln nicht automatisch löschen."
 ],
 "Quy tắc tường lửa": [
  "Firewall rules",
  "Firewall-Regeln"
 ],
 "Giới hạn truy cập có thể chưa đúng.": [
  "Access restrictions may be incorrect.",
  "Zugriffsbeschränkungen könnten fehlerhaft sein."
 ],
 "Kiểm tra firewall qua Termius; không tự sửa rule.": [
  "Check the firewall via SSH; do not change rules automatically.",
  "Firewall per SSH prüfen; Regeln nicht automatisch ändern."
 ],
 "Dịch vụ Unbound": [
  "Unbound service",
  "Unbound-Dienst"
 ],
 "DNS upstream có thể gián đoạn.": [
  "DNS upstream may be interrupted.",
  "DNS-Upstream kann unterbrochen sein."
 ],
 "Kiểm tra Unbound qua Termius.": [
  "Check Unbound via SSH.",
  "Unbound per SSH prüfen."
 ],
 "Phân giải DNS có thể lỗi.": [
  "DNS resolution may fail.",
  "DNS-Auflösung kann fehlschlagen."
 ],
 "Kiểm tra Unbound trước Pi-hole.": [
  "Check Unbound before Pi-hole.",
  "Unbound vor Pi-hole prüfen."
 ],
 "Dịch vụ Pi-hole": [
  "Pi-hole service",
  "Pi-hole-Dienst"
 ],
 "DNS và chặn quảng cáo có thể gián đoạn.": [
  "DNS and ad blocking may be interrupted.",
  "DNS und Werbeblockierung können unterbrochen sein."
 ],
 "Kiểm tra Pi-hole sau Unbound.": [
  "Check Pi-hole after Unbound.",
  "Pi-hole nach Unbound prüfen."
 ],
 "DNS nội bộ": [
  "Local DNS",
  "Lokales DNS"
 ],
 "Thiết bị có thể không phân giải DNS qua VPN.": [
  "Devices may fail to resolve DNS through VPN.",
  "Geräte können DNS über VPN möglicherweise nicht auflösen."
 ],
 "Kiểm tra DNS nội bộ qua Termius.": [
  "Check local DNS via SSH.",
  "Lokales DNS per SSH prüfen."
 ],
 "Quảng cáo có thể không được chặn.": [
  "Ads may not be blocked.",
  "Werbung wird möglicherweise nicht blockiert."
 ],
 "Kiểm tra DNS mẫu và gravity; không xóa danh sách.": [
  "Check sample DNS and Gravity; do not delete lists.",
  "DNS-Stichprobe und Gravity prüfen; Listen nicht löschen."
 ],
 "Dịch vụ Apple có thể bị ảnh hưởng.": [
  "Apple services may be affected.",
  "Apple-Dienste können betroffen sein."
 ],
 "Đối chiếu allowlist Apple; không xóa.": [
  "Review the Apple allowlist; do not delete it.",
  "Apple-Allowlist prüfen; nicht löschen."
 ],
 "Chính sách DNS có thể chưa đúng.": [
  "DNS policy may be incorrect.",
  "DNS-Richtlinie könnte fehlerhaft sein."
 ],
 "Đối chiếu nhóm DNS trong Dashboard.": [
  "Review DNS groups in Dashboard.",
  "DNS-Gruppen im Dashboard prüfen."
 ],
 "Dịch vụ Dashboard": [
  "Dashboard service",
  "Dashboard-Dienst"
 ],
 "Có thể không mở được Dashboard.": [
  "Dashboard may not open.",
  "Dashboard ist möglicherweise nicht erreichbar."
 ],
 "Kiểm tra Dashboard qua Termius.": [
  "Check Dashboard via SSH.",
  "Dashboard per SSH prüfen."
 ],
 "Quản trị VPN có thể gián đoạn.": [
  "VPN management may be interrupted.",
  "VPN-Verwaltung kann unterbrochen sein."
 ],
 "Chạy golden doctor qua Termius; không tự restart broker.": [
  "Run golden doctor via SSH; do not restart the broker automatically.",
  "golden doctor per SSH ausführen; Broker nicht automatisch neu starten."
 ],
 "Phản hồi Dashboard nội bộ": [
  "Local Dashboard response",
  "Lokale Dashboard-Antwort"
 ],
 "Dashboard có thể không phản hồi.": [
  "Dashboard may not respond.",
  "Dashboard antwortet möglicherweise nicht."
 ],
 "Lịch Agent": [
  "Agent schedule",
  "Agent-Zeitplan"
 ],
 "Không có kiểm tra định kỳ đáng tin cậy.": [
  "No reliable periodic checks.",
  "Keine zuverlässigen regelmäßigen Prüfungen."
 ],
 "Kiểm tra lịch Agent qua Termius.": [
  "Check Agent schedule via SSH.",
  "Agent-Zeitplan per SSH prüfen."
 ],
 "Không đủ bằng chứng khẳng định VPN/DNS đang tốt.": [
  "Not enough evidence to confirm VPN/DNS health.",
  "Nicht genügend Nachweise für den VPN/DNS-Zustand."
 ],
 "Chờ mẫu mới hoặc chạy golden doctor qua Termius.": [
  "Wait for a fresh sample or run golden doctor via SSH.",
  "Auf neue Stichprobe warten oder golden doctor per SSH ausführen."
 ],
 "Đối chiếu profile": [
  "Profile review",
  "Profilprüfung"
 ],
 "Chưa xác minh đầy đủ danh sách thiết bị.": [
  "Device list is not fully verified.",
  "Geräteliste nicht vollständig bestätigt."
 ],
 "Đối chiếu profile trong Dashboard; không ghi đè.": [
  "Review profiles in Dashboard; do not overwrite.",
  "Profile im Dashboard prüfen; nicht überschreiben."
 ],
 "Có peer cần đối chiếu; chưa kết luận xâm nhập.": [
  "A peer needs review; no intrusion is established.",
  "Ein Peer muss geprüft werden; kein Eindringen nachgewiesen."
 ],
 "Đối chiếu trong Security Center; không tự xóa.": [
  "Review in Security Center; do not delete automatically.",
  "Im Security Center prüfen; nicht automatisch löschen."
 ],
 "Profile được đánh dấu lộ khóa": [
  "Profiles flagged for key exposure",
  "Profile mit markierter Schlüsselexposition"
 ],
 "Có profile được đánh dấu cần thay khóa.": [
  "Some profiles are flagged for key replacement.",
  "Profile sind zum Schlüsselwechsel markiert."
 ],
 "Đối chiếu profile trong Security Center; không dùng lại khóa đã lộ.": [
  "Review profiles in Security Center; do not reuse exposed keys.",
  "Profile im Security Center prüfen; exponierte Schlüssel nicht wiederverwenden."
 ],
 "Chế độ Dashboard": [
  "Dashboard mode",
  "Dashboard-Modus"
 ],
 "Chế độ truy cập cần đối chiếu.": [
  "Access mode requires review.",
  "Zugriffsmodus muss geprüft werden."
 ],
 "Kiểm tra thiết lập WireGuard Only; không mở cổng công cộng.": [
  "Check WireGuard Only settings; do not open public ports.",
  "WireGuard-Only-Einstellungen prüfen; keine öffentlichen Ports freigeben."
 ],
 "Tải CPU": [
  "CPU load",
  "CPU-Last"
 ],
 "CPU cao và tải trung bình 5 phút cao.": [
  "High CPU and high 5-minute load average.",
  "Hohe CPU-Auslastung und hohe 5-Minuten-Durchschnittslast."
 ],
 "Xem Tài nguyên; không tự khởi động lại.": [
  "View Resources; do not restart automatically.",
  "Ressourcen ansehen; nicht automatisch neu starten."
 ],
 "Cập nhật Gravity": [
  "Gravity update",
  "Gravity-Aktualisierung"
 ],
 "Danh sách DNS có thể đã cũ hoặc nguồn tải thất bại.": [
  "DNS lists may be out of date or a source download failed.",
  "DNS-Listen könnten veraltet sein oder ein Download ist fehlgeschlagen."
 ],
 "Kiểm tra lần cập nhật Gravity; giữ nguyên danh sách.": [
  "Check the last Gravity update; keep the lists unchanged.",
  "Letzte Gravity-Aktualisierung prüfen; Listen unverändert lassen."
 ],
 "Máy có thể thiếu RAM.": [
  "The server may be low on RAM.",
  "Der Server könnte zu wenig RAM haben."
 ],
 "Dung lượng đĩa": [
  "Disk capacity",
  "Speicherplatz"
 ],
 "Máy có thể thiếu dung lượng.": [
  "The server may be low on disk space.",
  "Der Server könnte zu wenig freien Speicher haben."
 ],
 "Kiểm tra dung lượng đĩa qua Termius.": [
  "Check disk space via SSH.",
  "Speicherplatz per SSH prüfen."
 ],
 "Lịch backup": [
  "Backup schedule",
  "Sicherungszeitplan"
 ],
 "Backup định kỳ có thể không chạy.": [
  "Scheduled backups may not be running.",
  "Geplante Sicherungen laufen möglicherweise nicht."
 ],
 "Kiểm tra lịch backup qua Termius.": [
  "Check the backup schedule via SSH.",
  "Sicherungszeitplan per SSH prüfen."
 ],
 "Lần chạy backup": [
  "Backup run",
  "Sicherungslauf"
 ],
 "Lần backup gần nhất có thể lỗi.": [
  "The latest backup run may have failed.",
  "Letzter Sicherungslauf möglicherweise fehlgeschlagen."
 ],
 "Kiểm tra Recovery và log backup qua Termius.": [
  "Check Recovery and backup logs via SSH.",
  "Recovery und Sicherungsprotokolle per SSH prüfen."
 ],
 "Độ mới backup nội bộ": [
  "Local backup freshness",
  "Aktualität lokaler Sicherung"
 ],
 "Bản nội bộ chưa đủ mới.": [
  "The local backup is not recent enough.",
  "Lokale Sicherung ist nicht aktuell genug."
 ],
 "Kiểm tra lịch backup và Recovery.": [
  "Check the backup schedule and Recovery.",
  "Sicherungszeitplan und Recovery prüfen."
 ],
 "Toàn vẹn backup nội bộ": [
  "Local backup integrity",
  "Integrität lokaler Sicherung"
 ],
 "Bản nội bộ mới nhất chưa đạt kiểm tra.": [
  "The latest local backup failed verification.",
  "Neueste lokale Sicherung hat Prüfung nicht bestanden."
 ],
 "Kiểm tra bản mới nhất trong Recovery.": [
  "Check the latest backup in Recovery.",
  "Neueste Sicherung in Recovery prüfen."
 ],
 "➕ Tạo profile": [
  "➕ Create profile",
  "➕ Profil erstellen"
 ],
 "📲 Thêm thiết bị": [
  "📲 Add device",
  "📲 Gerät hinzufügen"
 ],
 "🗑 Thu hồi thiết bị": [
  "🗑 Revoke device",
  "🗑 Gerät widerrufen"
 ],
 "Mở Dashboard nội bộ": [
  "Open private Dashboard",
  "Privates Dashboard öffnen"
 ],
 "Xem chẩn đoán DNS": [
  "View DNS diagnostics",
  "DNS-Diagnose ansehen"
 ],
 "Kiểm tra Backup": [
  "Check Backup",
  "Sicherung prüfen"
 ],
 "Đối chiếu bảo mật": [
  "Review security",
  "Sicherheit prüfen"
 ],
 "Xem tài nguyên": [
  "View resources",
  "Ressourcen ansehen"
 ],
 "🏠 Tổng quan": [
  "🏠 Overview",
  "🏠 Übersicht"
 ],
 "🩺 Chẩn đoán": [
  "🩺 Diagnostics",
  "🩺 Diagnose"
 ],
 "📱 Thiết bị VPN": [
  "📱 VPN devices",
  "📱 VPN-Geräte"
 ],
 "🛡️ Bảo mật": [
  "🛡️ Security",
  "🛡️ Sicherheit"
 ],
 "📊 Tài nguyên máy chủ": [
  "📊 Server resources",
  "📊 Serverressourcen"
 ],
 "📱 Thiết bị": [
  "📱 Devices",
  "📱 Geräte"
 ],
 "🛡 Bảo mật": [
  "🛡 Security",
  "🛡 Sicherheit"
 ],
 "Profile ẩn": [
  "Hidden profile",
  "Verborgenes Profil"
 ],
 "Kết nối gần đây: ": [
  "Recent connections: ",
  "Kürzliche Verbindungen: "
 ],
 "đã thu hồi": [
  "revoked",
  "widerrufen"
 ],
 "đã tắt": [
  "disabled",
  "deaktiviert"
 ],
 "đã tắt (đánh dấu lộ khóa)": [
  "disabled (flagged for key exposure)",
  "deaktiviert (Schlüsselexposition markiert)"
 ],
 "đã hết hạn": [
  "expired",
  "abgelaufen"
 ],
 ": chưa ghi nhận bắt tay (từ dữ liệu hiện có)": [
  ": no recorded handshake (from available data)",
  ": kein aufgezeichneter Handshake (verfügbare Daten)"
 ],
 " trước": [
  " ago",
  " zuvor"
 ],
 ": bắt tay ": [
  ": handshake ",
  ": Handshake "
 ],
 " trước)": [
  " ago)",
  " zuvor)"
 ],
 ": không có bắt tay trong 5 phút qua (lần cuối ": [
  ": no handshake in the last 5 minutes (last ",
  ": kein Handshake in den letzten 5 Minuten (zuletzt "
 ],
 "Chưa cần thao tác trên máy chủ.": [
  "No server action needed yet.",
  "Noch keine Aktion am Server nötig."
 ],
 "Chưa đủ dữ liệu. Chờ mẫu mới; nếu vẫn chưa rõ, kiểm tra qua Termius.": [
  "Insufficient data. Wait for a fresh sample; if still unclear, check via SSH.",
  "Zu wenig Daten. Auf neue Stichprobe warten; sonst per SSH prüfen."
 ],
 " giây": [
  " seconds",
  " Sekunden"
 ],
 " giờ": [
  " hours",
  " Stunden"
 ],
 "Chưa xác minh: chưa có snapshot hợp lệ.": [
  "Unverified: no valid snapshot.",
  "Nicht bestätigt: kein gültiger Snapshot."
 ],
 " · giờ Đức": [
  " · German time",
  " · deutsche Zeit"
 ],
 "Mẫu Telegram: ": [
  "Telegram sample: ",
  "Telegram-Stichprobe: "
 ],
 "\n\nChọn 1 trong 8 mục. Chỉ đọc; không điều khiển máy chủ qua Telegram.": [
  "\n\nChoose one of eight sections. Read-only; no server control via Telegram.",
  "\n\nEinen von acht Bereichen wählen. Nur lesen; keine Serversteuerung per Telegram."
 ],
 " Cần xử lý: ": [
  " Needs action: ",
  " Handlungsbedarf: "
 ],
 "WireGuard vẫn chạy theo mẫu hiện tại.": [
  "WireGuard is running according to the current sample.",
  "WireGuard läuft laut aktueller Stichprobe."
 ],
 "Việc cần làm: ": [
  "Recommended action: ",
  "Empfohlene Aktion: "
 ],
 "Đang": [
  "Current",
  "Aktuell"
 ],
 "Chờ mẫu mới thứ hai; chưa xác nhận sự cố đã hết. Không tự khởi động lại dịch vụ.": [
  "Wait for the second fresh sample; recovery has not been confirmed. Do not restart services automatically.",
  "Auf zweite neue Stichprobe warten; Wiederherstellung nicht bestätigt. Dienste nicht automatisch neu starten."
 ],
 "Nếu cần kiểm tra thêm, mở Termius.": [
  "Open SSH if more checks are needed.",
  "Bei weiteren Prüfungen SSH öffnen."
 ],
 "Chờ mẫu mới hoặc kiểm tra qua Termius; không kết luận sự cố vẫn đang xảy ra.": [
  "Wait for a fresh sample or check via SSH; do not conclude the incident is ongoing.",
  "Auf neue Stichprobe warten oder per SSH prüfen; kein Fortbestehen des Vorfalls ableiten."
 ],
 " — chờ xác nhận lỗi": [
  " — awaiting failure confirmation",
  " — Fehlerbestätigung ausstehend"
 ],
 " — cần đối chiếu": [
  " — review needed",
  " — Prüfung erforderlich"
 ],
 "Profile hết hạn — cần đối chiếu": [
  "Expired profile — review needed",
  "Abgelaufenes Profil — Prüfung erforderlich"
 ],
 " việc: ": [
  " items: ",
  " Punkte: "
 ],
 "Dữ liệu giám sát chưa đủ; không kết luận các phần chưa đo.": [
  "Monitoring data is insufficient; no conclusions about unmeasured areas.",
  "Zu wenig Überwachungsdaten; keine Aussagen über nicht gemessene Bereiche."
 ],
 "🟡 Cần theo dõi": [
  "🟡 Monitor",
  "🟡 Beobachten"
 ],
 ": chưa đạt; đang chờ mẫu xác nhận.": [
  ": failed; awaiting confirmatory sample.",
  ": fehlgeschlagen; Bestätigungsstichprobe ausstehend."
 ],
 "Còn cần xem: ": [
  "Still to review: ",
  "Noch zu prüfen: "
 ],
 "Chưa đủ dữ liệu để kết luận VPN/DNS có lỗi.": [
  "Insufficient data to conclude that VPN/DNS has failed.",
  "Zu wenig Daten, um einen VPN/DNS-Fehler festzustellen."
 ],
 "Chưa cần đổi profile hay khởi động lại máy.": [
  "No need to change profiles or reboot yet.",
  "Noch kein Bedarf, Profile zu ändern oder neu zu starten."
 ],
 "Agent đã có mẫu mới; đang xác nhận phục hồi.": [
  "Agent has a fresh sample; verifying recovery.",
  "Agent hat neue Stichprobe; Wiederherstellung wird bestätigt."
 ],
 ": cần đối chiếu.": [
  ": review needed.",
  ": Prüfung erforderlich."
 ],
 "Xem mục tương ứng trong Dashboard; nếu không mở được, dùng Termius.": [
  "See the corresponding Dashboard section; if unavailable, use SSH.",
  "Entsprechenden Dashboard-Bereich ansehen; falls nicht erreichbar, SSH verwenden."
 ],
 "Mở Termius nếu cần kiểm tra sâu.": [
  "Open SSH for deeper checks.",
  "Für weitere Prüfungen SSH öffnen."
 ],
 ": Chưa xác minh.": [
  ": Unverified.",
  ": Nicht bestätigt."
 ],
 "Có profile hết hạn; cần đối chiếu.": [
  "An expired profile needs review.",
  "Ein abgelaufenes Profil muss geprüft werden."
 ],
 "CPU: Chưa xác minh.": [
  "CPU: Unverified.",
  "CPU: Nicht bestätigt."
 ],
 "Còn cần đối chiếu: ": [
  "Still needs review: ",
  "Noch zu prüfen: "
 ],
 "Dữ liệu Agent chưa đủ tin cậy; không kết luận VPN/DNS từ mẫu cũ.": [
  "Agent data is not reliable enough; do not infer VPN/DNS health from an old sample.",
  "Agent-Daten nicht zuverlässig genug; VPN/DNS-Zustand nicht aus alter Stichprobe ableiten."
 ],
 "Không xác nhận đường Internet/DNS trên iPhone.": [
  "Does not verify Internet/DNS on the iPhone.",
  "Prüft Internet/DNS auf dem iPhone nicht."
 ],
 "🟢 Không cần làm gì": [
  "🟢 No action needed",
  "🟢 Keine Aktion erforderlich"
 ],
 "Kiểm tra phía máy chủ đạt.": [
  "Server-side checks passed.",
  "Serverseitige Prüfungen bestanden."
 ],
 "VPN và DNS: Đạt · Tài nguyên: Đủ RAM/đĩa · Backup nội bộ: Đạt.": [
  "VPN and DNS: Pass · Resources: Enough RAM/disk · Local backup: Pass.",
  "VPN und DNS: Bestanden · Ressourcen: Genügend RAM/Speicher · Lokale Sicherung: Bestanden."
 ],
 "Mẫu đã thu, không chạy kiểm tra trực tiếp từ Telegram.": [
  "Collected sample; no direct checks run from Telegram.",
  "Erfasste Stichprobe; keine direkten Prüfungen per Telegram."
 ],
 "🩺 Chẩn đoán — ": [
  "🩺 Diagnostics — ",
  "🩺 Diagnose — "
 ],
 "Không có lỗi đã xác nhận": [
  "No confirmed failures",
  "Keine bestätigten Fehler"
 ],
 " qua 2 mẫu": [
  " across 2 samples",
  " anhand von 2 Stichproben"
 ],
 "chờ xác nhận": [
  "awaiting confirmation",
  "Bestätigung ausstehend"
 ],
 " (chờ xác nhận)": [
  " (awaiting confirmation)",
  " (Bestätigung ausstehend)"
 ],
 "Nguyên nhân gốc: chưa xác minh.": [
  "Root cause: unverified.",
  "Grundursache: nicht bestätigt."
 ],
 "Mẫu Agent: ": [
  "Agent sample: ",
  "Agent-Stichprobe: "
 ],
 "Profile và handshake: Chưa xác minh.": [
  "Profiles and handshakes: Unverified.",
  "Profile und Handshakes: Nicht bestätigt."
 ],
 " profile đã cấu hình · ": [
  " configured profiles · ",
  " konfigurierte Profile · "
 ],
 " kết nối gần đây.": [
  " recently connected.",
  " kürzlich verbunden."
 ],
 " để xem tiếp.": [
  " to view more.",
  " für weitere Details."
 ],
 "Tên từng profile: Chưa xác minh.": [
  "Individual profile names: Unverified.",
  "Einzelne Profilnamen: Nicht bestätigt."
 ],
 "Chưa xác minh thời điểm bắt tay cụ thể": [
  "Exact handshake time unverified",
  "Genauer Handshake-Zeitpunkt nicht bestätigt"
 ],
 "Chưa ghi nhận handshake từ peer đang có": [
  "No recorded handshake from current peers",
  "Kein aufgezeichneter Handshake aktueller Peers"
 ],
 "Bắt tay gần nhất cách đây ": [
  "Latest handshake was ",
  "Letzter Handshake vor "
 ],
 " handshake trong 5 phút tại thời điểm lấy mẫu.": [
  " handshakes within 5 minutes at sample time.",
  " Handshakes innerhalb von 5 Minuten zum Stichprobenzeitpunkt."
 ],
 "Peer chưa quản lý: ": [
  "Unmanaged peers: ",
  "Nicht verwaltete Peers: "
 ],
 "Mẫu thiết bị: ": [
  "Device sample: ",
  "Geräte-Stichprobe: "
 ],
 "Profile chưa dùng không phải lỗi. Handshake không chứng minh iPhone vào web được.": [
  "Unused profiles are not a failure. A handshake does not prove iPhone web access.",
  "Ungenutzte Profile sind kein Fehler. Ein Handshake bestätigt keinen Webzugriff am iPhone."
 ],
 "Bật VPN admin để quản lý. Thêm thiết bị: Tạo profile riêng cho thiết bị này; chưa hỗ trợ đăng ký bằng khóa công khai. Mới mặc định không có quyền Dashboard. Thu hồi: chọn máy, xác nhận hoặc Hủy.": [
  "Enable admin VPN to manage. Add device: create a separate profile for it; public-key registration is not yet supported. New profiles have no Dashboard access by default. To revoke, select a device and confirm or cancel.",
  "Admin-VPN zur Verwaltung aktivieren. Gerät hinzufügen: eigenes Profil erstellen; Registrierung per öffentlichem Schlüssel noch nicht unterstützt. Neue Profile haben standardmäßig keinen Dashboard-Zugriff. Zum Widerrufen Gerät wählen und bestätigen oder abbrechen."
 ],
 "Báo kết nối lại: /reconnect (cài đặt).": [
  "Reconnect alerts: /reconnect (settings).",
  "Wiederverbindungswarnungen: /reconnect (Einstellungen)."
 ],
 "Nếu Dashboard không mở được, dùng Termius.": [
  "If Dashboard is unavailable, use SSH.",
  "Falls Dashboard nicht erreichbar ist, SSH verwenden."
 ],
 "🛡️ Bảo mật — ": [
  "🛡️ Security — ",
  "🛡️ Sicherheit — "
 ],
 "Có peer/profile cần đối chiếu": [
  "Peers/profiles need review",
  "Peers/Profile müssen geprüft werden"
 ],
 "Tường lửa: ": [
  "Firewall: ",
  "Firewall: "
 ],
 "Chưa thấy rủi ro trong phần đã đo": [
  "No risk detected in measured areas",
  "Keine Risiken in gemessenen Bereichen erkannt"
 ],
 "Chế độ cấu hình Dashboard: WireGuard Only; yêu cầu peer có quyền quản trị.": [
  "Dashboard configuration: WireGuard Only; an authorized admin peer is required.",
  "Dashboard-Konfiguration: WireGuard Only; autorisierter Admin-Peer erforderlich."
 ],
 "Có fallback mật khẩu; không khẳng định WireGuard Only.": [
  "Password fallback exists; WireGuard Only cannot be confirmed.",
  "Passwort-Fallback vorhanden; WireGuard Only nicht bestätigt."
 ],
 "Chế độ Dashboard: Chưa xác minh.": [
  "Dashboard mode: Unverified.",
  "Dashboard-Modus: Nicht bestätigt."
 ],
 "Profile được đánh dấu lộ khóa: ": [
  "Profiles flagged for key exposure: ",
  "Profile mit markierter Schlüsselexposition: "
 ],
 " · Hết hạn: ": [
  " · Expired: ",
  " · Abgelaufen: "
 ],
 " Chưa có bằng chứng xâm nhập chỉ từ số đếm này.": [
  " These counts alone do not establish intrusion.",
  " Diese Zahlen allein belegen kein Eindringen."
 ],
 "Việc cần làm: đối chiếu peer/profile ": [
  "Recommended action: review peers/profiles ",
  "Empfohlene Aktion: Peers/Profile prüfen "
 ],
 "trong Dashboard → Bảo mật; nếu không mở được, dùng Termius.": [
  "in Dashboard → Security; if unavailable, use SSH.",
  "im Dashboard → Sicherheit; falls nicht erreichbar, SSH verwenden."
 ],
 "Rủi ro peer/profile: Chưa xác minh.": [
  "Peer/profile risk: Unverified.",
  "Peer-/Profilrisiko: Nicht bestätigt."
 ],
 "Chặn truy cập công cộng: chưa thử từ bên ngoài.": [
  "Public access blocking: not tested externally.",
  "Sperre öffentlicher Zugriffe: nicht extern getestet."
 ],
 "Chưa đạt: ": [
  "Failed: ",
  "Fehlgeschlagen: "
 ],
 "6/6 kiểm tra lõi đạt": [
  "6/6 core checks passed",
  "6/6 Kernprüfungen bestanden"
 ],
 "Agent mất mẫu không chứng minh VPN hỏng.": [
  "Missing Agent samples do not prove VPN failure.",
  "Fehlende Agent-Stichproben belegen keinen VPN-Fehler."
 ],
 "Mẫu mở rộng: ": [
  "Extended sample: ",
  "Erweiterte Stichprobe: "
 ],
 "Lịch Agent: ": [
  "Agent schedule: ",
  "Agent-Zeitplan: "
 ],
 "Mẫu mới nhất: ": [
  "Latest sample: ",
  "Neueste Stichprobe: "
 ],
 "đang chạy": [
  "running",
  "läuft"
 ],
 "📊 Tài nguyên máy chủ\nChưa xác minh CPU/tải, RAM, swap và đĩa.\n": [
  "📊 Server resources\nCPU/load, RAM, swap and disk not verified.\n",
  "📊 Serverressourcen\nCPU/Last, RAM, Swap und Speicher nicht bestätigt.\n"
 ],
 "% (mẫu ngắn)": [
  "% (short sample)",
  "% (kurze Stichprobe)"
 ],
 "RAM/đĩa đủ theo ngưỡng hiện có.": [
  "RAM/disk sufficient at current thresholds.",
  "RAM/Speicher nach aktuellen Schwellenwerten ausreichend."
 ],
 "RAM khả dụng: ": [
  "Available RAM: ",
  "Verfügbarer RAM: "
 ],
 "Đĩa trống: ": [
  "Free disk: ",
  "Freier Speicher: "
 ],
 " luồng logic.": [
  " logical threads.",
  " logische Threads."
 ],
 "Chưa đủ chuỗi mẫu để kết luận quá tải kéo dài.": [
  "Insufficient samples to conclude sustained overload.",
  "Zu wenig Stichproben, um anhaltende Überlastung festzustellen."
 ],
 "Cần theo dõi: ": [
  "Monitor: ",
  "Beobachten: "
 ],
 "Áp lực kéo dài đã xác nhận: ": [
  "Confirmed sustained pressure: ",
  "Bestätigte anhaltende Belastung: "
 ],
 "RAM thấp": [
  "low RAM",
  "wenig RAM"
 ],
 "đĩa thấp": [
  "low disk space",
  "wenig Speicherplatz"
 ],
 "Lần chạy hoặc toàn vẹn cần kiểm tra": [
  "Backup run or integrity needs review",
  "Sicherungslauf oder Integrität prüfen"
 ],
 "Bản nội bộ đạt; phục hồi ngoài VPS chưa xác minh": [
  "Local backup passed; off-server recovery unverified",
  "Lokale Sicherung bestanden; externe Wiederherstellung nicht bestätigt"
 ],
 "Bản nội bộ mới nhất: ": [
  "Latest local backup: ",
  "Neueste lokale Sicherung: "
 ],
 "Manifest từng file: ": [
  "Per-file manifest: ",
  "Manifest je Datei: "
 ],
 "Lịch tiếp theo: ": [
  "Next scheduled run: ",
  "Nächster geplanter Lauf: "
 ],
 "Có, đã kiểm tra": [
  "Yes, verified",
  "Ja, geprüft"
 ],
 "Lần chạy gần nhất: ": [
  "Latest run: ",
  "Letzter Lauf: "
 ],
 " Không kết luận bản cũ hỏng chỉ vì lần chạy mới lỗi.": [
  " A failed new run alone does not mean an older backup is corrupt.",
  " Ein fehlgeschlagener neuer Lauf allein bedeutet nicht, dass eine ältere Sicherung beschädigt ist."
 ],
 "Lần chạy, toàn vẹn, lịch tiếp theo: Chưa xác minh.": [
  "Run, integrity, next schedule: Unverified.",
  "Lauf, Integrität, nächster Zeitplan: Nicht bestätigt."
 ],
 "Bản mã hóa ngoài VPS: Chưa xác minh.": [
  "Off-server encrypted copy: Unverified.",
  "Externe verschlüsselte Kopie: Nicht bestätigt."
 ],
 "Phục hồi cô lập: Chưa xác minh cho bản hiện tại.": [
  "Isolated recovery: Unverified for current backup.",
  "Isolierte Wiederherstellung: für aktuelle Sicherung nicht bestätigt."
 ],
 "Không suy ra đã phục hồi từ checksum.": [
  "Checksum verification does not prove recovery.",
  "Prüfsummenprüfung bestätigt keine Wiederherstellung."
 ],
 "Dashboard chưa đạt hoặc chưa xác minh đường truy cập nội bộ. Mở Termius, chạy sudo golden doctor để kiểm tra. Không mở cổng công cộng.": [
  "Dashboard failed or its private access path is unverified. Run sudo golden doctor via SSH. Do not open public ports.",
  "Dashboard fehlgeschlagen oder privater Zugriff nicht bestätigt. sudo golden doctor per SSH ausführen. Keine öffentlichen Ports öffnen."
 ],
 "Bật HOME+ hoặc Full Tunnel có quyền quản trị rồi mở địa chỉ nội bộ:": [
  "Enable admin HOME+ or Full Tunnel, then open the private address:",
  "ADMIN-HOME+ oder Full Tunnel aktivieren und private Adresse öffnen:"
 ],
 "Hoặc http://10.66.66.1:8888/": [
  "Or http://10.66.66.1:8888/",
  "Oder http://10.66.66.1:8888/"
 ],
 "Nếu không mở được, dùng Termius. Không mở cổng công cộng.": [
  "If unavailable, use SSH. Do not open public ports.",
  "Falls nicht erreichbar, SSH verwenden. Keine öffentlichen Ports öffnen."
 ],
 "Chế độ xác thực: Chưa xác minh.": [
  "Authentication mode: Unverified.",
  "Authentifizierungsmodus: Nicht bestätigt."
 ],
 "Lệnh không được hỗ trợ.": [
  "Unsupported command.",
  "Nicht unterstützter Befehl."
 ],
 "Kiểm tra wg0. Giữ nguyên profile và khóa.": [
  "Check wg0. Preserve profiles and keys.",
  "wg0 prüfen. Profile und Schlüssel beibehalten."
 ],
 "Kiểm tra Unbound. Không cần tạo lại profile.": [
  "Check Unbound. No need to recreate profiles.",
  "Unbound prüfen. Profile nicht neu erstellen."
 ],
 "Thiết bị có thể không mở được website qua VPN.": [
  "Devices may not open websites through VPN.",
  "Geräte können Websites über VPN möglicherweise nicht öffnen."
 ],
 "Kiểm tra Pi-hole sau Unbound. Giữ nguyên cấu hình.": [
  "Check Pi-hole after Unbound. Preserve configuration.",
  "Pi-hole nach Unbound prüfen. Konfiguration beibehalten."
 ],
 "DNS qua VPN có thể không phân giải được tên miền.": [
  "VPN DNS may fail to resolve domains.",
  "VPN-DNS kann Domains möglicherweise nicht auflösen."
 ],
 "Đối chiếu Bảo mật; không tự sửa hoặc xóa rule.": [
  "Review Security; do not modify or delete rules automatically.",
  "Sicherheit prüfen; Regeln nicht automatisch ändern oder löschen."
 ],
 "Giới hạn truy cập cần đối chiếu.": [
  "Access restrictions need review.",
  "Zugriffsbeschränkungen müssen geprüft werden."
 ],
 "Kiểm tra dịch vụ Dashboard.": [
  "Check the Dashboard service.",
  "Dashboard-Dienst prüfen."
 ],
 "Trang quản trị có thể không truy cập được.": [
  "The administration page may be unavailable.",
  "Die Verwaltungsseite ist möglicherweise nicht erreichbar."
 ],
 "Chạy sudo golden doctor; không tự restart broker.": [
  "Run sudo golden doctor; do not restart the broker automatically.",
  "sudo golden doctor ausführen; Broker nicht automatisch neu starten."
 ],
 "Kiểm tra chính sách DNS; giữ danh sách hiện có.": [
  "Check DNS policy; preserve existing lists.",
  "DNS-Richtlinie prüfen; vorhandene Listen beibehalten."
 ],
 "Chặn quảng cáo có thể bị ảnh hưởng.": [
  "Ad blocking may be affected.",
  "Werbeblockierung kann betroffen sein."
 ],
 "Đối chiếu allowlist Apple; không tự xóa.": [
  "Review Apple allowlist; do not delete automatically.",
  "Apple-Allowlist prüfen; nicht automatisch löschen."
 ],
 "Đối chiếu chính sách DNS.": [
  "Review DNS policy.",
  "DNS-Richtlinie prüfen."
 ],
 "Chính sách DNS cần kiểm tra.": [
  "DNS policy needs review.",
  "DNS-Richtlinie muss geprüft werden."
 ],
 "Kiểm tra lịch Agent; không khởi động lại VPN chỉ vì Agent lỗi.": [
  "Check Agent schedule; do not restart VPN just because Agent failed.",
  "Agent-Zeitplan prüfen; VPN nicht nur wegen Agent-Fehler neu starten."
 ],
 "Giám sát có thể gián đoạn; không kết luận VPN lỗi.": [
  "Monitoring may be interrupted; do not conclude VPN failure.",
  "Überwachung kann unterbrochen sein; keinen VPN-Fehler ableiten."
 ],
 "Backup định kỳ": [
  "Scheduled backup",
  "Geplante Sicherung"
 ],
 "Xem lần chạy gần nhất và log Backup.": [
  "View the latest run and Backup log.",
  "Letzten Lauf und Sicherungsprotokoll ansehen."
 ],
 "Lần backup gần nhất lỗi hoặc bản nội bộ quá 36 giờ; không kết luận bản cũ hỏng.": [
  "Latest backup failed or local backup is older than 36 hours; do not conclude older backups are corrupt.",
  "Letzte Sicherung fehlgeschlagen oder lokale Sicherung älter als 36 Stunden; keine Beschädigung älterer Sicherungen ableiten."
 ],
 "Kiểm tra bản nội bộ trong Recovery. Không xóa bản cũ.": [
  "Check the local backup in Recovery. Do not delete older backups.",
  "Lokale Sicherung in Recovery prüfen. Ältere Sicherungen nicht löschen."
 ],
 "Bản nội bộ chưa vượt qua kiểm tra toàn vẹn.": [
  "Local backup has not passed integrity checks.",
  "Lokale Sicherung hat Integritätsprüfung nicht bestanden."
 ],
 "Kiểm tra lịch backup.": [
  "Check the backup schedule.",
  "Sicherungszeitplan prüfen."
 ],
 "Xem dung lượng đĩa trong Máy chủ; không tự xóa backup.": [
  "View disk space in Server; do not delete backups automatically.",
  "Speicherplatz unter Server ansehen; Sicherungen nicht automatisch löschen."
 ],
 "Đĩa trống dưới 10%; ghi dữ liệu/backup có thể bị ảnh hưởng.": [
  "Free disk below 10%; writes/backups may be affected.",
  "Freier Speicher unter 10 %; Schreibvorgänge/Sicherungen können betroffen sein."
 ],
 "Xem Máy chủ → Tài nguyên; không tự dừng dịch vụ.": [
  "View Server → Resources; do not stop services automatically.",
  "Server → Ressourcen ansehen; Dienste nicht automatisch stoppen."
 ],
 "RAM thấp (dưới 160 MiB hoặc 10%) kéo dài; dịch vụ có thể chậm.": [
  "Sustained low RAM (below 160 MiB or 10%); services may slow down.",
  "Anhaltend wenig RAM (unter 160 MiB oder 10 %); Dienste können langsamer werden."
 ],
 "Xem Máy chủ → Tài nguyên; không tự restart.": [
  "View Server → Resources; do not restart automatically.",
  "Server → Ressourcen ansehen; nicht automatisch neu starten."
 ],
 "CPU từ 90% và tải 5 phút từ số luồng CPU trở lên kéo dài; dịch vụ có thể chậm.": [
  "Sustained CPU at 90% or more and 5-minute load at least the number of CPU threads; services may slow down.",
  "Anhaltende CPU-Auslastung ab 90 % und 5-Minuten-Last mindestens Anzahl der CPU-Threads; Dienste können langsamer werden."
 ],
 "Kiểm tra lịch và kết quả cập nhật Gravity; không xóa hoặc sửa danh sách DNS.": [
  "Check Gravity schedule and results; do not delete or edit DNS lists.",
  "Gravity-Zeitplan und Ergebnisse prüfen; DNS-Listen nicht löschen oder ändern."
 ],
 "Gravity quá 8 ngày hoặc nguồn đang bật tải thất bại; danh sách có thể cũ.": [
  "Gravity older than 8 days or enabled source download failed; lists may be outdated.",
  "Gravity älter als 8 Tage oder Download aktiver Quelle fehlgeschlagen; Listen können veraltet sein."
 ],
 "CPU steal từ 20% kéo dài. Máy ảo đang chờ CPU từ máy chủ.": [
  "Sustained CPU steal of at least 20%. The VM is waiting for host CPU.",
  "Anhaltender CPU-Steal ab 20 %. VM wartet auf Host-CPU."
 ],
 "Lần backup gần nhất lỗi.": [
  "Latest backup run failed.",
  "Letzter Sicherungslauf fehlgeschlagen."
 ],
 "Bản nội bộ gần nhất quá 36 giờ.": [
  "Latest local backup is over 36 hours old.",
  "Letzte lokale Sicherung älter als 36 Stunden."
 ],
 " Không kết luận bản cũ hỏng.": [
  " Does not mean older backups are corrupt.",
  " Bedeutet nicht, dass ältere Sicherungen beschädigt sind."
 ],
 "Đang xác nhận phục hồi (1/2)": [
  "Confirming recovery (1/2)",
  "Wiederherstellung wird bestätigt (1/2)"
 ],
 "Đang chờ xác nhận phục hồi (0/2)": [
  "Waiting to confirm recovery (0/2)",
  "Wiederherstellungsbestätigung ausstehend (0/2)"
 ],
 "Đã báo lỗi trước đó; dữ liệu hiện tại chưa xác minh": [
  "Previously reported failure; current data unverified",
  "Zuvor gemeldeter Fehler; aktuelle Daten nicht bestätigt"
 ],
 "Mở Termius. ": [
  "Open SSH. ",
  "SSH öffnen. "
 ],
 "Máy chủ → Backup": [
  "Server → Backup",
  "Server → Sicherung"
 ],
 "Máy chủ → Tài nguyên": [
  "Server → Resources",
  "Server → Ressourcen"
 ],
 "VPN → Bảo mật thiết bị": [
  "VPN → Device security",
  "VPN → Gerätesicherheit"
 ],
 "Máy chủ → Chẩn đoán": [
  "Server → Diagnostics",
  "Server → Diagnose"
 ],
 " Nếu không mở được Dashboard, dùng Termius.": [
  " If Dashboard is unavailable, use SSH.",
  " Falls Dashboard nicht erreichbar ist, SSH verwenden."
 ],
 "Mở Dashboard → ": [
  "Open Dashboard → ",
  "Dashboard öffnen → "
 ],
 "Chưa có mẫu Agent mới.": [
  "No fresh Agent sample yet.",
  "Noch keine neue Agent-Stichprobe."
 ],
 "Đã ": [
  "Already ",
  "Seit "
 ],
 " phút chưa có mẫu Agent mới.": [
  " minutes without a fresh Agent sample.",
  " Minuten keine neue Agent-Stichprobe."
 ],
 "Chưa có mẫu Agent đáng tin cậy; chưa biết thời điểm mẫu cuối.": [
  "No reliable Agent sample; last sample time unknown.",
  "Keine zuverlässige Agent-Stichprobe; Zeitpunkt der letzten Stichprobe unbekannt."
 ],
 " Chưa kết luận VPN lỗi.\nKiểm tra lịch Agent qua ": [
  " Does not establish VPN failure.\nCheck Agent schedule via ",
  " Kein VPN-Fehler nachgewiesen.\nAgent-Zeitplan prüfen über "
 ],
 "Dashboard; nếu không mở được, dùng Termius.": [
  "Dashboard; if unavailable, use SSH.",
  "Dashboard; falls nicht erreichbar, SSH verwenden."
 ],
 "🟡 Không nhận được tín hiệu Agent\n": [
  "🟡 Agent signal missing\n",
  "🟡 Agent-Signal fehlt\n"
 ],
 "🟢 Agent đã có dữ liệu trở lại. Hai mẫu mới hợp lệ.": [
  "🟢 Agent data is back. Two valid fresh samples.",
  "🟢 Agent-Daten wieder verfügbar. Zwei gültige neue Stichproben."
 ],
 "\nVẫn cần kiểm tra: ": [
  "\nStill needs review: ",
  "\nNoch zu prüfen: "
 ],
 " cần xử lý\n": [
  " needs action\n",
  " erfordert Aktion\n"
 ],
 "\nGiám sát Agent chưa đủ dữ liệu.": [
  "\nAgent monitoring data is insufficient.",
  "\nZu wenig Agent-Überwachungsdaten."
 ],
 " đã phục hồi.\nHai mẫu mới liên tiếp đạt.": [
  " recovered.\nTwo fresh consecutive samples passed.",
  " wiederhergestellt.\nZwei aufeinanderfolgende neue Stichproben bestanden."
 ],
 " vẫn cần kiểm tra.": [
  " still needs review.",
  " muss weiterhin geprüft werden."
 ],
 " Chưa đủ dữ liệu để kết luận VPN/DNS có lỗi.\nViệc cần làm: ": [
  " Insufficient data to conclude VPN/DNS failure.\nRecommended action: ",
  " Zu wenig Daten, um VPN/DNS-Fehler festzustellen.\nEmpfohlene Aktion: "
 ],
 "Kiểm tra lịch Agent qua Dashboard; nếu không mở được, dùng Termius.": [
  "Check Agent schedule in Dashboard; if unavailable, use SSH.",
  "Agent-Zeitplan im Dashboard prüfen; falls nicht erreichbar, SSH verwenden."
 ],
 "Mở Termius, kiểm tra lịch Agent. Không khởi động lại VPN.": [
  "Open SSH and check Agent schedule. Do not restart VPN.",
  "SSH öffnen und Agent-Zeitplan prüfen. VPN nicht neu starten."
 ],
 "🟡 Cần theo dõi: giám sát\n": [
  "🟡 Monitor: monitoring\n",
  "🟡 Beobachten: Überwachung\n"
 ],
 "🟢 Giám sát đã phục hồi\nHai mẫu Agent mới hợp lệ. Không suy diễn tình trạng VPN từ việc Agent hoạt động.": [
  "🟢 Monitoring recovered\nTwo valid fresh Agent samples. Do not infer VPN status from Agent operation.",
  "🟢 Überwachung wiederhergestellt\nZwei gültige neue Agent-Stichproben. VPN-Zustand nicht aus Agent-Betrieb ableiten."
 ],
 "Hai mẫu mới cùng xác nhận kiểm tra không đạt.": [
  "Two fresh samples confirm the check failed.",
  "Zwei neue Stichproben bestätigen fehlgeschlagene Prüfung."
 ],
 "WireGuard vẫn chạy theo mẫu hiện tại. ": [
  "WireGuard is running according to the current sample. ",
  "WireGuard läuft laut aktueller Stichprobe. "
 ],
 "Nhiều mẫu liên tiếp không đạt trong ít nhất 5 phút.": [
  "Multiple consecutive failed samples for at least 5 minutes.",
  "Mehrere aufeinanderfolgende fehlgeschlagene Stichproben über mindestens 5 Minuten."
 ],
 "Lỗi đã xác nhận trước đó; mẫu mới hiện vẫn chưa đạt.": [
  "Previously confirmed failure; fresh sample still fails.",
  "Zuvor bestätigter Fehler; neue Stichprobe weiterhin fehlgeschlagen."
 ],
 "\nẢnh hưởng: ": [
  "\nImpact: ",
  "\nAuswirkung: "
 ],
 "\nViệc cần làm: ": [
  "\nRecommended action: ",
  "\nEmpfohlene Aktion: "
 ],
 " đã phục hồi\nHai mẫu mới của ": [
  " recovered\nTwo new samples of ",
  " wiederhergestellt\nZwei neue Stichproben von "
 ],
 " đều đạt. Không cần xử lý thêm sự cố này.": [
  " both passed. No further action for this incident.",
  " bestanden. Keine weitere Aktion für diesen Vorfall."
 ],
 "\nPhục hồi đã xác nhận trước đó; mẫu hiện tại vẫn hợp lệ.": [
  "\nRecovery previously confirmed; current sample remains valid.",
  "\nWiederherstellung zuvor bestätigt; aktuelle Stichprobe weiterhin gültig."
 ],
 "\nDữ liệu giám sát chưa đủ; chưa kết luận toàn hệ thống ổn.": [
  "\nMonitoring data is insufficient; overall system health not established.",
  "\nZu wenig Überwachungsdaten; Gesamtzustand nicht bestätigt."
 ],
 "📅 Tổng kết ": [
  "📅 Summary ",
  "📅 Zusammenfassung "
 ],
 " ngày có mẫu": [
  " days sampled",
  " Tage mit Stichproben"
 ],
 "\nChưa có dữ liệu lịch sử. Không kết luận backup, sự cố hoặc xu hướng.": [
  "\nNo historical data. No conclusions about backup, incidents or trends.",
  "\nKeine Verlaufsdaten. Keine Aussagen zu Sicherung, Vorfällen oder Trends."
 ],
 "): lần chạy ": [
  "): run ",
  "): Lauf "
 ],
 " · toàn vẹn ": [
  " · integrity ",
  " · Integrität "
 ],
 " · cần đối chiếu lịch/độ mới": [
  " · review schedule/freshness",
  " · Zeitplan/Aktualität prüfen"
 ],
 "Backup: chưa xác minh trong kỳ": [
  "Backup: unverified during period",
  "Sicherung: im Zeitraum nicht bestätigt"
 ],
 "Đĩa trống: chưa xác minh": [
  "Free disk: unverified",
  "Freier Speicher: nicht bestätigt"
 ],
 "Đĩa trống (": [
  "Free disk (",
  "Freier Speicher ("
 ],
 "Sự cố: ": [
  "Incidents: ",
  "Vorfälle: "
 ],
 " ngày có ghi nhận": [
  " days with recorded incidents",
  " Tage mit erfassten Vorfällen"
 ],
 " trong các ngày có mẫu": [
  " on sampled days",
  " an Tagen mit Stichproben"
 ],
 "Đầu → cuối kỳ (trung bình mẫu): RAM khả dụng ": [
  "Start → end (sample average): available RAM ",
  "Beginn → Ende (Stichprobenmittel): verfügbarer RAM "
 ],
 " MiB · đĩa trống ": [
  " MiB · free disk ",
  " MiB · freier Speicher "
 ],
 " điểm %": [
  " percentage points",
  " Prozentpunkte"
 ],
 " · CPU chưa đủ mẫu": [
  " · insufficient CPU samples",
  " · zu wenig CPU-Stichproben"
 ],
 "Xu hướng: chưa đủ mẫu theo giờ/ngày để kết luận.": [
  "Trend: insufficient hourly/daily samples to conclude.",
  "Trend: zu wenig Stunden-/Tagesstichproben für eine Aussage."
 ],
 "Chỉ thống kê mẫu đã thu; không xác nhận phục hồi ngoài VPS.": [
  "Only collected samples are counted; does not verify off-server recovery.",
  "Nur erfasste Stichproben werden gezählt; keine Bestätigung externer Wiederherstellung."
 ],
 "Xem tổng quan": [
  "View overview",
  "Übersicht ansehen"
 ],
 "Xem Tài nguyên": [
  "View Resources",
  "Ressourcen ansehen"
 ],
 "Golden Ops: ảnh chụp Telegram đã cập nhật.": [
  "Golden Ops: Telegram snapshot updated.",
  "Golden Ops: Telegram-Snapshot aktualisiert."
 ],
 "Golden Ops: chưa xác minh dữ liệu Telegram.": [
  "Golden Ops: Telegram data not verified.",
  "Golden Ops: Telegram-Daten nicht bestätigt."
 ],
 "📊 Tài nguyên": [
  "📊 Resources",
  "📊 Ressourcen"
 ],
 "Chạm một nút…": [
  "Tap a button…",
  "Eine Schaltfläche antippen…"
 ],
 "⬅️ Quay lại": [
  "⬅️ Back",
  "⬅️ Zurück"
 ],
 "hủy": [
  "cancel",
  "abbrechen"
 ],
 "Huỷ": [
  "Cancel",
  "Abbrechen"
 ],
 "huỷ": [
  "cancel",
  "abbrechen"
 ],
 "❌ Hủy": [
  "❌ Cancel",
  "❌ Abbrechen"
 ],
 "Thu hồi ": [
  "Revoke ",
  "Widerrufen "
 ],
 "Xác nhận tạo": [
  "Confirm creation",
  "Erstellung bestätigen"
 ],
 "Sao chép thông số": [
  "Copy parameters",
  "Parameter kopieren"
 ],
 "Mở cấu hình đầy đủ": [
  "Open full configuration",
  "Vollständige Konfiguration öffnen"
 ],
 "📱 Thiết bị\nChưa xác minh danh sách. Mất tín hiệu dữ liệu không đồng nghĩa VPN hỏng.": [
  "📱 Devices\nList not verified. Missing data does not mean VPN failure.",
  "📱 Geräte\nListe nicht bestätigt. Fehlende Daten bedeuten keinen VPN-Fehler."
 ],
 " profile hoạt động gần đây (60 giây)": [
  " profiles recently active (60 seconds)",
  " Profile kürzlich aktiv (60 Sekunden)"
 ],
 "vừa xong": [
  "just now",
  "gerade eben"
 ],
 "Đang nghỉ · ": [
  "Idle · ",
  "Inaktiv · "
 ],
 "chưa ghi nhận hoạt động": [
  "no activity recorded",
  "keine Aktivität aufgezeichnet"
 ],
 "đánh dấu lộ khóa": [
  "flagged for key exposure",
  "Schlüsselexposition markiert"
 ],
 "hết hạn": [
  "expired",
  "abgelaufen"
 ],
 " (không tính vào profile).": [
  " (not counted as profiles).",
  " (nicht als Profile gezählt)."
 ],
 "Chưa xác minh: ": [
  "Unverified: ",
  "Nicht bestätigt: "
 ],
 "Đo hoạt động máy chủ trong 60 giây; không xác nhận Internet/DNS.": [
  "Measures server activity within 60 seconds; does not verify Internet/DNS.",
  "Misst Serveraktivität innerhalb von 60 Sekunden; bestätigt Internet/DNS nicht."
 ],
 "Profile nghỉ không phải lỗi. Lịch sử thu hồi: Dashboard.": [
  "Idle profiles are not a failure. Revocation history: Dashboard.",
  "Inaktive Profile sind kein Fehler. Widerrufsverlauf: Dashboard."
 ],
 "/reconnect · báo kết nối lại.": [
  "/reconnect · reconnect alerts.",
  "/reconnect · Wiederverbindungswarnungen."
 ],
 "\nVPN, DNS và backup nội bộ đạt.": [
  "\nVPN, DNS and local backup passed.",
  "\nVPN, DNS und lokale Sicherung bestanden."
 ],
 "Chờ mẫu mới; chưa đóng sự cố.": [
  "Wait for a fresh sample; incident not closed.",
  "Auf neue Stichprobe warten; Vorfall nicht geschlossen."
 ],
 "Chưa đủ": [
  "Insufficient",
  "Nicht ausreichend"
 ],
 "Việc cần": [
  "Recommended action",
  "Empfohlene Aktion"
 ],
 "Còn cần": [
  "Still needs",
  "Noch erforderlich"
 ],
 "1 mẫu chưa đạt, chờ xác nhận": [
  "1 failed sample, awaiting confirmation",
  "1 fehlgeschlagene Stichprobe, Bestätigung ausstehend"
 ],
 " (đã xác nhận qua 2 mẫu)": [
  " (confirmed by 2 samples)",
  " (durch 2 Stichproben bestätigt)"
 ],
 "nguyên nhân gốc chưa xác minh.": [
  "root cause unverified.",
  "Grundursache nicht bestätigt."
 ],
 "WireGuard vẫn chạy theo mẫu. ": [
  "WireGuard is running according to the sample. ",
  "WireGuard läuft laut Stichprobe. "
 ],
 "Mẫu đã thu; ": [
  "Collected sample; ",
  "Erfasste Stichprobe; "
 ],
 "🩺 Kiểm tra lõi đạt theo mẫu đã thu.\nWireGuard, DNS, tường lửa, Dashboard và lịch Agent đạt.\nKhông chạy phép thử trực tiếp từ Telegram.": [
  "🩺 Core checks passed in the collected sample.\nWireGuard, DNS, firewall, Dashboard and Agent schedule passed.\nNo direct checks run from Telegram.",
  "🩺 Kernprüfungen in erfasster Stichprobe bestanden.\nWireGuard, DNS, Firewall, Dashboard und Agent-Zeitplan bestanden.\nKeine direkten Prüfungen per Telegram."
 ],
 "🩺 Chưa xác minh đủ kiểm tra.\nChờ mẫu Agent mới hoặc mở Termius.\nĐây là báo cáo mẫu đã thu.": [
  "🩺 Checks not fully verified.\nWait for a fresh Agent sample or open SSH.\nThis report uses collected samples.",
  "🩺 Prüfungen nicht vollständig bestätigt.\nAuf neue Agent-Stichprobe warten oder SSH öffnen.\nBericht basiert auf erfassten Stichproben."
 ],
 "WireGuard Only theo cấu hình": [
  "WireGuard Only as configured",
  "WireGuard Only laut Konfiguration"
 ],
 "Có fallback mật khẩu": [
  "Password fallback exists",
  "Passwort-Fallback vorhanden"
 ],
 "Chưa xác minh quyền Dashboard": [
  "Dashboard authorization unverified",
  "Dashboard-Berechtigung nicht bestätigt"
 ],
 "Chưa xác minh peer.": [
  "Peers unverified.",
  "Peers nicht bestätigt."
 ],
 "Đối chiếu: ": [
  "Review: ",
  "Prüfen: "
 ],
 " peer chưa quản lý · ": [
  " unmanaged peers · ",
  " nicht verwaltete Peers · "
 ],
 " lộ khóa (đánh dấu) · ": [
  " flagged key exposure · ",
  " markierte Schlüsselexposition · "
 ],
 " hết hạn.": [
  " expired.",
  " abgelaufen."
 ],
 "Không có peer chưa quản lý hoặc profile bị đánh dấu.": [
  "No unmanaged peers or flagged profiles.",
  "Keine nicht verwalteten Peers oder markierten Profile."
 ],
 "🛡️ Tường lửa: ": [
  "🛡️ Firewall: ",
  "🛡️ Firewall: "
 ],
 "🤖 Chưa có mẫu Agent đáng tin cậy.": [
  "🤖 No reliable Agent sample yet.",
  "🤖 Noch keine zuverlässige Agent-Stichprobe."
 ],
 "/6 kiểm tra lõi đạt theo mẫu": [
  "/6 core checks passed in sample",
  "/6 Kernprüfungen in Stichprobe bestanden"
 ],
 "\nLịch kiểm tra: ": [
  "\nCheck schedule: ",
  "\nPrüfzeitplan: "
 ],
 "Mất mẫu không đồng nghĩa VPN hỏng.": [
  "Missing samples do not mean VPN failure.",
  "Fehlende Stichproben bedeuten keinen VPN-Fehler."
 ],
 " trước.": [
  " ago.",
  " zuvor."
 ],
 "📊 Tài nguyên chưa xác minh.\nChờ mẫu CPU, RAM, swap và đĩa mới.": [
  "📊 Resources unverified.\nWait for fresh CPU, RAM, swap and disk samples.",
  "📊 Ressourcen nicht bestätigt.\nAuf neue CPU-, RAM-, Swap- und Speicherstichproben warten."
 ],
 "đĩa": [
  "disk",
  "Speicher"
 ],
 "Cần theo dõi ": [
  "Monitor ",
  "Beobachten "
 ],
 "Chưa xác minh CPU": [
  "CPU unverified",
  "CPU nicht bestätigt"
 ],
 "RAM và đĩa đủ theo ngưỡng": [
  "RAM and disk sufficient at thresholds",
  "RAM und Speicher nach Schwellenwerten ausreichend"
 ],
 " MiB · Đĩa còn ": [
  " MiB · Free disk ",
  " MiB · Freier Speicher "
 ],
 "💾 Backup nội bộ đạt": [
  "💾 Local backup passed",
  "💾 Lokale Sicherung bestanden"
 ],
 "💾 Backup cần xem": [
  "💾 Backup needs review",
  "💾 Sicherung muss geprüft werden"
 ],
 "💾 Backup chưa xác minh": [
  "💾 Backup unverified",
  "💾 Sicherung nicht bestätigt"
 ],
 "Chưa xác minh lần chạy và toàn vẹn.": [
  "Run and integrity unverified.",
  "Lauf und Integrität nicht bestätigt."
 ],
 "Lần chạy: ": [
  "Run: ",
  "Lauf: "
 ],
 " · Toàn vẹn: ": [
  " · Integrity: ",
  " · Integrität: "
 ],
 "Ngoài VPS: chưa xác minh · Phục hồi: chưa xác minh.": [
  "Off-server: unverified · Recovery: unverified.",
  "Extern: nicht bestätigt · Wiederherstellung: nicht bestätigt."
 ],
 "🌐 Dashboard nội bộ\nBật WireGuard bằng profile quản trị rồi mở Dashboard.": [
  "🌐 Private Dashboard\nEnable WireGuard using an admin profile, then open Dashboard.",
  "🌐 Privates Dashboard\nWireGuard mit Admin-Profil aktivieren und Dashboard öffnen."
 ],
 "🌐 Chưa xác minh đường quản trị WireGuard Only.\nMở Termius để kiểm tra; không mở cổng công cộng.": [
  "🌐 WireGuard Only admin path unverified.\nCheck via SSH; do not open public ports.",
  "🌐 WireGuard-Only-Adminzugriff nicht bestätigt.\nPer SSH prüfen; keine öffentlichen Ports öffnen."
 ],
 "Chưa hỗ trợ mục này.": [
  "This section is not supported.",
  "Dieser Bereich wird nicht unterstützt."
 ],
 " (chờ mẫu xác nhận)": [
  " (awaiting confirmatory sample)",
  " (Bestätigungsstichprobe ausstehend)"
 ],
 "chờ mẫu xác nhận": [
  "awaiting confirmatory sample",
  "Bestätigungsstichprobe ausstehend"
 ],
 "🩺 Chi tiết chẩn đoán — ": [
  "🩺 Diagnostic details — ",
  "🩺 Diagnosedetails — "
 ],
 "🩺 Chi tiết chẩn đoán — chưa xác minh đầy đủ": [
  "🩺 Diagnostic details — not fully verified",
  "🩺 Diagnosedetails — nicht vollständig bestätigt"
 ],
 "🩺 Chi tiết chẩn đoán — không có lỗi đã xác nhận": [
  "🩺 Diagnostic details — no confirmed failures",
  "🩺 Diagnosedetails — keine bestätigten Fehler"
 ],
 " nhóm kiểm tra lõi đạt theo mẫu đã thu; không chạy kiểm tra trực tiếp từ Telegram.": [
  " core check groups passed in collected samples; no direct checks run from Telegram.",
  " Kernprüfgruppen in erfassten Stichproben bestanden; keine direkten Prüfungen per Telegram."
 ],
 "Không có nhóm nào chưa đạt hoặc chưa xác minh trong mẫu này.": [
  "No groups failed or remained unverified in this sample.",
  "Keine Gruppen in dieser Stichprobe fehlgeschlagen oder unbestätigt."
 ],
 "Cần xem: ": [
  "Review: ",
  "Prüfen: "
 ],
 "Nguyên nhân gốc chưa xác minh. ": [
  "Root cause unverified. ",
  "Grundursache nicht bestätigt. "
 ],
 "⚪ Không xác minh được thiết bị hoặc quyền đã đổi. Chọn lại thiết bị.": [
  "⚪ Device could not be verified or permissions changed. Select again.",
  "⚪ Gerät konnte nicht bestätigt werden oder Rechte geändert. Erneut wählen."
 ],
 "‹ Thiết bị": [
  "‹ Devices",
  "‹ Geräte"
 ],
 "Kết nối gần đây:": [
  "Recent connections:",
  "Kürzliche Verbindungen:"
 ],
 "\nNếu cả VPS mất mạng hoặc tắt, bot cùng VPS không thể gửi cảnh báo. Kiểm tra qua OCI/Termius.": [
  "\nIf the VPS loses connectivity or shuts down, its bot cannot send alerts. Check via provider console/SSH.",
  "\nWenn VPS offline ist oder herunterfährt, kann sein Bot keine Warnungen senden. Über Anbieter-Konsole/SSH prüfen."
 ],
 "＋ Thêm thiết bị": [
  "＋ Add device",
  "＋ Gerät hinzufügen"
 ],
 "‹ Trang trước": [
  "‹ Previous page",
  "‹ Vorherige Seite"
 ],
 "Mở Dashboard": [
  "Open Dashboard",
  "Dashboard öffnen"
 ],
 "Cài đặt báo cáo": [
  "Report settings",
  "Berichtseinstellungen"
 ],
 "chẩn đoán": [
  "diagnostics",
  "Diagnose"
 ],
 "bảo mật": [
  "security",
  "Sicherheit"
 ],
 "tài nguyên": [
  "resources",
  "Ressourcen"
 ],
 "⚪ Chưa xác minh cài đặt báo cáo. Không tự bật lại.": [
  "⚪ Report settings unverified. Do not enable automatically.",
  "⚪ Berichtseinstellungen nicht bestätigt. Nicht automatisch aktivieren."
 ],
 "Tổng kết tháng": [
  "Monthly summary",
  "Monatsübersicht"
 ],
 "Tắt ": [
  "Disable ",
  "Deaktivieren "
 ],
 "Bật ": [
  "Enable ",
  "Aktivieren "
 ],
 "\n08:00 giờ Đức; tổng kết vào ngày 1. Không gửi bù ngoài 08–10h.": [
  "\n08:00 German time; summary on day 1. No catch-up outside 08–10h.",
  "\n08:00 deutsche Zeit; Übersicht am 1. Keine Nachholung außerhalb 08–10 Uhr."
 ],
 " · Tổng kết tháng: ": [
  " · Monthly summary: ",
  " · Monatsübersicht: "
 ],
 "Bật": [
  "On",
  "Ein"
 ],
 "Tắt": [
  "Off",
  "Aus"
 ],
 "🤖 Báo cáo tự chọn\nBáo sáng: ": [
  "🤖 Optional reports\nMorning report: ",
  "🤖 Optionale Berichte\nMorgenbericht: "
 ],
 "🔒 Quản lý qua Telegram chưa được cấp quyền hoặc chưa xác minh được máy chủ. Không có thay đổi.": [
  "🔒 Telegram management not authorized or server not verified. No changes made.",
  "🔒 Telegram-Verwaltung nicht autorisiert oder Server nicht bestätigt. Keine Änderungen."
 ],
 "➕ Thiết bị mới\nMuốn tải file .conf hoặc sao chép cấu hình đầy đủ? Chọn Tạo file cấu hình.\nHoặc nhập tên để dùng khóa tạo trên iPhone.": [
  "➕ New device\nWant a .conf file or full configuration? Select Create configuration file.\nOr enter a name to use a key generated on iPhone.",
  "➕ Neues Gerät\n.conf-Datei oder vollständige Konfiguration gewünscht? Konfigurationsdatei erstellen wählen.\nOder Namen eingeben, um auf dem iPhone erzeugten Schlüssel zu verwenden."
 ],
 "Tạo file cấu hình": [
  "Create configuration file",
  "Konfigurationsdatei erstellen"
 ],
 "Chưa xác minh quản lý thiết bị. Không có thay đổi.": [
  "Device management unverified. No changes made.",
  "Geräteverwaltung nicht bestätigt. Keine Änderungen."
 ],
 "Không có profile thường có thể thu hồi. Profile quản trị được bảo vệ.": [
  "No regular profile can be revoked. Admin profiles are protected.",
  "Kein normales Profil widerrufbar. Admin-Profile sind geschützt."
 ],
 "Quản lý thiết bị\nChọn profile thường muốn thu hồi.": [
  "Manage devices\nChoose a regular profile to revoke.",
  "Geräte verwalten\nNormales Profil zum Widerruf wählen."
 ],
 "Tên chưa hợp lệ. Dùng chữ, số hoặc dấu gạch; ví dụ iPhone-1.": [
  "Invalid name. Use letters, numbers or hyphens; e.g. iPhone-1.",
  "Ungültiger Name. Buchstaben, Zahlen oder Bindestriche verwenden; z. B. iPhone-1."
 ],
 "\nChọn chế độ VPN.": [
  "\nChoose VPN mode.",
  "\nVPN-Modus wählen."
 ],
 "Chưa đúng Interface Public Key. Dán đúng dòng Public Key trong mục Interface trên iPhone. Không gửi Private Key, PresharedKey/PSK hoặc file.": [
  "Incorrect Interface Public Key. Paste the Public Key from Interface on iPhone. Do not send Private Key, PresharedKey/PSK or a file.",
  "Falscher Interface Public Key. Public Key aus Interface am iPhone einfügen. Keinen Private Key, PresharedKey/PSK oder Datei senden."
 ],
 "\nInterface Public Key (iPhone): đã nhận, không hiện lại.\nProfile thường, không cấp quyền Dashboard. Xác nhận để nhận Peer Public Key (máy chủ) và thông số nhập tay.": [
  "\nInterface Public Key (iPhone): received, not displayed again.\nRegular profile, no Dashboard access. Confirm to receive Peer Public Key (server) and manual entry parameters.",
  "\nInterface Public Key (iPhone): empfangen, nicht erneut angezeigt.\nNormales Profil, kein Dashboard-Zugriff. Bestätigen, um Peer Public Key (Server) und manuelle Eingabeparameter zu erhalten."
 ],
 "Xác nhận tạo · 4/4\n": [
  "Confirm creation · 4/4\n",
  "Erstellung bestätigen · 4/4\n"
 ],
 "Đã hủy. VPN không thay đổi.": [
  "Cancelled. VPN unchanged.",
  "Abgebrochen. VPN unverändert."
 ],
 "➕ Tạo file cấu hình · 1/3\nNhập tên thiết bị. Khóa riêng và PSK chỉ lưu trên VPS; tải qua Dashboard admin.": [
  "➕ Create configuration file · 1/3\nEnter device name. Private key and PSK stay on VPS; download via admin Dashboard.",
  "➕ Konfigurationsdatei erstellen · 1/3\nGerätenamen eingeben. Privater Schlüssel und PSK bleiben auf VPS; Download per Admin-Dashboard."
 ],
 "\nProfile thường, không quyền Dashboard. Tải file hoặc sao chép cấu hình qua Dashboard.": [
  "\nRegular profile, no Dashboard access. Download file or copy configuration via Dashboard.",
  "\nNormales Profil, kein Dashboard-Zugriff. Datei laden oder Konfiguration per Dashboard kopieren."
 ],
 "Xác nhận tạo · 3/3\n": [
  "Confirm creation · 3/3\n",
  "Erstellung bestätigen · 3/3\n"
 ],
 "🔑 Interface Public Key · 3/4\nTrên iPhone: WireGuard → + → Tạo từ đầu.\nSao chép đúng dòng Public Key trong mục Interface (khóa của iPhone) và dán vào đây.\nKhông gửi Private Key, PresharedKey/PSK hoặc file. Peer Public Key là khóa máy chủ, bot trả sau khi xác nhận — không dán khóa đó ở bước này.": [
  "🔑 Interface Public Key · 3/4\nOn iPhone: WireGuard → + → Create from scratch.\nCopy the Public Key in Interface (the iPhone key) and paste here.\nDo not send Private Key, PresharedKey/PSK or a file. Peer Public Key is the server key, returned after confirmation — do not paste it at this step.",
  "🔑 Interface Public Key · 3/4\nAm iPhone: WireGuard → + → Neu erstellen.\nPublic Key unter Interface (iPhone-Schlüssel) kopieren und hier einfügen.\nKeinen Private Key, PresharedKey/PSK oder Datei senden. Peer Public Key ist der Server-Schlüssel; wird nach Bestätigung zurückgegeben — hier nicht einfügen."
 ],
 "Tên profile không thể hiện an toàn trong chat. Không thu hồi.": [
  "Profile name cannot be safely shown in chat. Not revoked.",
  "Profilname kann im Chat nicht sicher angezeigt werden. Nicht widerrufen."
 ],
 "?\nThiết bị này sẽ mất quyền VPN. Các thiết bị khác giữ nguyên.": [
  "?\nThis device will lose VPN access. Other devices remain unchanged.",
  "?\nDieses Gerät verliert VPN-Zugriff. Andere Geräte bleiben unverändert."
 ],
 "⚪ Thiết bị có thể đã thay đổi hoặc chưa xác minh. Làm mới rồi xác nhận lại; không bấm lại nút cũ.": [
  "⚪ Device may have changed or is unverified. Refresh and confirm again; do not reuse old button.",
  "⚪ Gerät möglicherweise geändert oder nicht bestätigt. Aktualisieren und erneut bestätigen; alte Schaltfläche nicht erneut nutzen."
 ],
 "⚪ Máy chủ chưa xác nhận thao tác. Không bấm lại; mở Thiết bị để đối chiếu.": [
  "⚪ Server did not confirm action. Do not retry; open Devices to review.",
  "⚪ Server hat Aktion nicht bestätigt. Nicht erneut versuchen; Geräte zur Prüfung öffnen."
 ],
 "✅ Đã tạo ": [
  "✅ Created ",
  "✅ Erstellt "
 ],
 "\nThông số công khai · sao chép cả khối.\n<pre>": [
  "\nPublic parameters · copy the entire block.\n<pre>",
  "\nÖffentliche Parameter · ganzen Block kopieren.\n<pre>"
 ],
 "Không phải file .conf. Khóa riêng và PSK chỉ qua Dashboard admin.": [
  "Not a .conf file. Private key and PSK only via admin Dashboard.",
  "Keine .conf-Datei. Privater Schlüssel und PSK nur per Admin-Dashboard."
 ],
 "Giữ khóa Interface trên iPhone. PSK để trống cho profile khóa cục bộ này.": [
  "Keep the Interface key on iPhone. Leave PSK blank for this local-key profile.",
  "Interface-Schlüssel am iPhone behalten. PSK für dieses lokale Schlüsselprofil leer lassen."
 ],
 ". Các profile khác không bị đổi.": [
  ". Other profiles are unchanged.",
  ". Andere Profile bleiben unverändert."
 ],
 "✅ Đã thu hồi ": [
  "✅ Revoked ",
  "✅ Widerrufen "
 ],
 "Chạm một nút bên dưới.": [
  "Tap a button below.",
  "Eine Schaltfläche unten antippen."
 ],
 " Luồng đang chờ đã hủy.": [
  " Pending flow cancelled.",
  " Ausstehender Vorgang abgebrochen."
 ],
 "Nút cũ đã hết hạn sau khi khởi động lại. Gõ /menu rồi chọn lại.": [
  "Old button expired after restart. Type /menu and choose again.",
  "Alte Schaltfläche nach Neustart abgelaufen. /menu eingeben und erneut wählen."
 ],
 "Nút đã hết hạn. Mở /menu.": [
  "Button expired. Open /menu.",
  "Schaltfläche abgelaufen. /menu öffnen."
 ],
 "Chưa xác minh thay đổi báo cáo.": [
  "Report change not verified.",
  "Berichtsänderung nicht bestätigt."
 ],
 "Xác nhận đã hết hạn hoặc đã xử lý. Không gửi lại thao tác.": [
  "Confirmation expired or already processed. Do not resend the operation.",
  "Bestätigung abgelaufen oder bereits verarbeitet. Aktion nicht erneut senden."
 ],
 " vừa kết nối lại. Handshake mới; chưa xác nhận Internet trên thiết bị.": [
  " reconnected. New handshake; Internet on device not verified.",
  " erneut verbunden. Neuer Handshake; Internet am Gerät nicht bestätigt."
 ],
 "📱 Báo kết nối lại: ": [
  "📱 Reconnect alerts: ",
  "📱 Wiederverbindungswarnungen: "
 ],
 "BẬT": [
  "ON",
  "EIN"
 ],
 "TẮT": [
  "OFF",
  "AUS"
 ],
 "\nBáo một lần khi có handshake mới sau ít nhất 15 phút không bắt tay, nếu có mẫu liên tục. Không báo offline, không báo khi vừa bật.": [
  "\nOne alert for a new handshake after at least 15 minutes without one, if samples are continuous. No offline alert or alert on activation.",
  "\nEine Warnung bei neuem Handshake nach mindestens 15 Minuten ohne Handshake, wenn kontinuierliche Stichproben vorliegen. Keine Offline-Warnung oder Warnung bei Aktivierung."
 ],
 "\n/reconnect_on — bật · /reconnect_off — tắt.": [
  "\n/reconnect_on — enable · /reconnect_off — disable.",
  "\n/reconnect_on — aktivieren · /reconnect_off — deaktivieren."
 ],
 "Báo kết nối lại: Chưa xác minh cài đặt. Không gửi thông báo khi state không hợp lệ.": [
  "Reconnect alerts: settings unverified. No alerts sent when state is invalid.",
  "Wiederverbindungswarnungen: Einstellungen nicht bestätigt. Bei ungültigem Zustand keine Meldungen."
 ],
 " · /reconnect để đổi.": [
  " · /reconnect to change.",
  " · /reconnect zum Ändern."
 ],
 "Báo kết nối lại: ": [
  "Reconnect alerts: ",
  "Wiederverbindungswarnungen: "
 ],
 "Báo kết nối lại: Chưa xác minh.": [
  "Reconnect alerts: Unverified.",
  "Wiederverbindungswarnungen: Nicht bestätigt."
 ],
 "Golden Ops Telegram: kết nối chưa xác nhận; thử lại có giới hạn.": [
  "Golden Ops Telegram: connection unconfirmed; bounded retry.",
  "Golden Ops Telegram: Verbindung nicht bestätigt; begrenzte Wiederholungen."
 ],
 "Golden Ops Telegram: không khởi động được.": [
  "Golden Ops Telegram: startup failed.",
  "Golden Ops Telegram: Start fehlgeschlagen."
 ],
 "Đạt": [
  "Passed",
  "Bestanden"
 ],
 "Chưa đạt": [
  "Failed",
  "Nicht bestanden"
 ],
 "Cần kiểm tra": [
  "Needs checking",
  "Prüfen"
 ],
 "Chưa xác minh": [
  "Not verified",
  "Nicht bestätigt"
 ],
 "Chặn quảng cáo": [
  "Ad blocking",
  "Werbeblockierung"
 ],
 "Nhóm DNS mặc định": [
  "Default DNS group",
  "Standard-DNS-Gruppe"
 ],
 "Bộ quản lý VPN": [
  "VPN manager",
  "VPN-Verwaltung"
 ],
 "Mẫu Agent": [
  "Agent sample",
  "Agent-Messung"
 ],
 "Peer chưa quản lý": [
  "Unmanaged peer",
  "Nicht verwalteter Peer"
 ],
 "RAM khả dụng": [
  "Available RAM",
  "Verfügbarer RAM"
 ],
 "Kiểm tra tài nguyên trước khi chạy backup.": [
  "Check resources before running backup.",
  "Ressourcen vor Backup prüfen."
 ],
 "Tường lửa": [
  "Firewall",
  "Firewall"
 ],
 "chưa xác minh": [
  "not verified",
  "nicht verifiziert"
 ],
 "Chưa xác minh đầy đủ": [
  "Not fully verified",
  "Nicht vollständig bestätigt"
 ],
 "Không có": [
  "Unavailable",
  "Nicht verfügbar"
 ],
 "Xem chẩn đoán": [
  "View diagnostics",
  "Diagnose ansehen"
 ],
 "Xem bảo mật": [
  "View security",
  "Sicherheit ansehen"
 ],
 "Quay lại": [
  "Back",
  "Zurück"
 ],
 "‹ Quay lại": [
  "‹ Back",
  "‹ Zurück"
 ],
 "Hủy": [
  "Cancel",
  "Abbrechen"
 ],
 "Quản lý": [
  "Manage",
  "Verwalten"
 ],
 "Chi tiết": [
  "Details",
  "Details"
 ],
 "Xem thiết bị": [
  "View devices",
  "Geräte ansehen"
 ],
 " phút": [
  " minutes",
  " Minuten"
 ],
 " ngày": [
  " days",
  " Tage"
 ],
 "Còn ": [
  "Remaining: ",
  "Noch "
 ],
 ". Gõ /clients": [
  ". Type /clients",
  ". /clients eingeben"
 ],
 " có peer · ": [
  " peers present · ",
  " Peers vorhanden · "
 ],
 "Swap dùng: ": [
  "Swap used: ",
  "Swap belegt: "
 ],
 "Load 1/5/15 phút: ": [
  "Load 1/5/15 min: ",
  "Last 1/5/15 Min.: "
 ],
 "giám sát Agent": [
  "Agent monitoring",
  "Agent-Überwachung"
 ],
 "☀️ Báo sáng\n": [
  "☀️ Morning report\n",
  "☀️ Morgenbericht\n"
 ],
 " · RAM còn ": [
  " · RAM available ",
  " · RAM verfügbar "
 ],
 "Báo sáng": [
  "Morning report",
  "Morgenbericht"
 ],
 "\nThông số công khai · sao chép cả khối.\n": [
  "\nPublic parameters · copy the entire block.\n",
  "\nÖffentliche Parameter · ganzen Block kopieren.\n"
 ],
 "Tổng quan": [
  "Overview",
  "Übersicht"
 ],
 "Chẩn đoán": [
  "Diagnostics",
  "Diagnose"
 ],
 "Thiết bị VPN": [
  "VPN devices",
  "VPN-Geräte"
 ],
 "Bảo mật": [
  "Security",
  "Sicherheit"
 ],
 "Tài nguyên máy chủ": [
  "Server resources",
  "Serverressourcen"
 ],
 "Thiết bị": [
  "Devices",
  "Geräte"
 ],
 "Tài nguyên": [
  "Resources",
  "Ressourcen"
 ]
}
# Reports intentionally use lower-case status labels.
for _label in ('Đạt','Chưa đạt','Cần kiểm tra','Chưa xác minh'):
    TRANSLATIONS.setdefault(_label.lower(),[x.lower() for x in TRANSLATIONS[_label]])
# Longest match first so whole sentences take precedence over fragments.
_PATTERN=re.compile('|'.join(re.escape(k) for k in sorted(TRANSLATIONS,key=len,reverse=True)))
_PRE=re.compile(r'(<pre>.*?</pre>)',re.DOTALL)

def selected_language(path=None):
    try:
        raw=read(LANGUAGE if path is None else Path(path),False,limit=8,owners={0})
        if raw in (b'en\n',b'vi\n',b'de\n'):return raw[:2].decode('ascii')
    except (OSError,ValueError):pass
    return 'en'

def localize_text(text, language):
    if language=='vi' or not isinstance(text,str):return text
    col=1 if language=='de' else 0
    parts=_PRE.split(text)
    return ''.join(part if i%2 else _PATTERN.sub(lambda m:TRANSLATIONS[m.group()][col],part) for i,part in enumerate(parts))

def localize_body(method, body, language):
    """Copy only display fields on the three outgoing presentation methods."""
    if method not in ('sendMessage','editMessageText','answerCallbackQuery') or body is None or language=='vi':return body
    out=dict(body)
    if isinstance(out.get('text'),str):out['text']=localize_text(out['text'],language)
    markup=out.get('reply_markup')
    if isinstance(markup,dict):
        markup=dict(markup);out['reply_markup']=markup
        for key in ('keyboard','inline_keyboard'):
            if key in markup:
                markup[key]=[[dict(button,text=localize_text(button['text'],language)) if isinstance(button,dict) and isinstance(button.get('text'),str) else button for button in row] for row in markup[key]]
        if isinstance(markup.get('input_field_placeholder'),str):markup['input_field_placeholder']=localize_text(markup['input_field_placeholder'],language)
    return out

def navigation_aliases(source):
    """Allow translated keyboard labels only for the existing finite navigation actions.
    No translation of arbitrary incoming content or privileged flow inputs."""
    out=dict(source)
    for key,action in source.items():
        for lang in ('en','de'):
            label=localize_text(key,lang)
            if label in out and out[label]!=action:raise ValueError('conflicting menu translation')
            out[label]=action
    return out
