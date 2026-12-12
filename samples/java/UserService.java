// Mã DEMO cố ý chứa lỗ hổng để thử công cụ quét. KHÔNG dùng trong sản phẩm thật.
// Mỗi phương thức lỗi có một phương thức an toàn tương ứng ngay bên dưới để so sánh.
package demo;

import java.io.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.sql.*;
import javax.xml.parsers.DocumentBuilderFactory;

public class UserService {
    private static final String UPLOAD_DIR = "/var/uploads/";

    // CWE-89: nối chuỗi người dùng nhập vào câu SQL
    public ResultSet findByName(Connection conn, String name) throws SQLException {
        Statement st = conn.createStatement();
        return st.executeQuery("SELECT * FROM users WHERE name = '" + name + "'");
    }

    public ResultSet findByNameSafe(Connection conn, String name) throws SQLException {
        PreparedStatement ps = conn.prepareStatement("SELECT * FROM users WHERE name = ?");
        ps.setString(1, name);
        return ps.executeQuery();
    }

    // CWE-78: chạy lệnh hệ điều hành với dữ liệu người dùng
    public Process ping(String host) throws IOException {
        return Runtime.getRuntime().exec("ping -c 1 " + host);
    }

    public Process pingSafe(String host) throws IOException {
        if (!host.matches("[A-Za-z0-9.-]{1,253}")) {
            throw new IllegalArgumentException("host không hợp lệ");
        }
        return new ProcessBuilder("ping", "-c", "1", host).start();
    }

    // CWE-502: giải tuần tự hóa dữ liệu không tin cậy
    public Object loadSession(InputStream in) throws Exception {
        ObjectInputStream ois = new ObjectInputStream(in);
        return ois.readObject();
    }

    // CWE-22: path traversal khi đọc file người dùng chỉ định
    public byte[] readUpload(String filename) throws IOException {
        return Files.readAllBytes(Paths.get(UPLOAD_DIR + filename));
    }

    public byte[] readUploadSafe(String filename) throws IOException {
        Path base = Paths.get(UPLOAD_DIR).toRealPath();
        Path target = base.resolve(filename).normalize();
        if (!target.startsWith(base)) {
            throw new SecurityException("Đường dẫn không hợp lệ");
        }
        return Files.readAllBytes(target);
    }

    // CWE-327: băm mật khẩu bằng MD5
    public byte[] hashPassword(String password) throws Exception {
        return MessageDigest.getInstance("MD5").digest(password.getBytes("UTF-8"));
    }

    // CWE-611: XML parser không tắt thực thể ngoài (XXE)
    public org.w3c.dom.Document parseXml(InputStream in) throws Exception {
        DocumentBuilderFactory f = DocumentBuilderFactory.newInstance();
        return f.newDocumentBuilder().parse(in);
    }

    // Hàm nghiệp vụ bình thường, dùng để thử "Sinh unit test"
    public static double applyDiscount(double price, double percent) {
        return price - price * percent / 100.0;
    }
}
