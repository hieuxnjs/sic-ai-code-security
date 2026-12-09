package com.sic.demo;

import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;

public class UserDao {
    private final Connection connection;

    public UserDao(Connection connection) {
        this.connection = connection;
    }

    // Mẫu có lỗ hổng SQL Injection (CWE-89)
    public ResultSet findByNameVulnerable(String username) throws SQLException {
        Statement stmt = connection.createStatement();
        String sql = "SELECT id, username, role FROM users WHERE username = '" + username + "'";
        return stmt.executeQuery(sql);
    }

    // Mẫu an toàn sử dụng PreparedStatement
    @SuppressWarnings("unused")
    public ResultSet findByNameSafe(String username) throws SQLException {
        String sql = "SELECT id, username, role FROM users WHERE username = ?";
        PreparedStatement ps = connection.prepareStatement(sql);
        ps.setString(1, username);
        return ps.executeQuery();
    }
}
