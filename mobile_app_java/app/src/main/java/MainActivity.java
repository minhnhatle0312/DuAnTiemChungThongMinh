package com.svms;

import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.widget.ImageView;
import android.widget.TextView;
import android.widget.Toast;
import androidx.appcompat.app.AppCompatActivity;
import androidx.cardview.widget.CardView;
import com.google.android.material.button.MaterialButton;
import com.squareup.picasso.Picasso;

/**
 * MainActivity: Màn hình Dashboard dành cho Phụ huynh
 * Chức năng: Xem lịch tiêm sắp tới, QR Check-in, Chat AI, và Tìm phòng khám.
 */
public class MainActivity extends AppCompatActivity {

    private TextView txtWelcome, txtNextVaccine, txtDaysLeft;
    private ImageView imgAvatar;
    private CardView cardQrCheckin, cardChatAi, cardHistory, cardMap;
    private MaterialButton btnBookNow;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        // 1. ÁNH XẠ VIEW (UI Mapping)
        initViews();

        // 2. KIỂM TRA ĐĂNG NHẬP (Session Check)
        // Giống như requireLogin() ở JS, nếu chưa có Token thì đá về LoginActivity
        if (!UserSession.isLoggedIn(this)) {
            startActivity(new Intent(MainActivity.this, LoginActivity.class));
            finish();
            return;
        }

        // 3. TẢI DỮ LIỆU NGƯỜI DÙNG (Dynamic Profile)
        loadUserProfile();

        // 4. GẮN SỰ KIỆN TƯƠNG TÁC (Event Listeners)
        setupClickListeners();
    }

    private void initViews() {
        txtWelcome = findViewById(R.id.txtWelcome);
        txtNextVaccine = findViewById(R.id.txtNextVaccine);
        txtDaysLeft = findViewById(R.id.txtDaysLeft);
        imgAvatar = findViewById(R.id.imgAvatar);
        cardQrCheckin = findViewById(R.id.cardQrCheckin);
        cardChatAi = findViewById(R.id.cardChatAi);
        cardHistory = findViewById(R.id.cardHistory);
        cardMap = findViewById(R.id.cardMap);
        btnBookNow = findViewById(R.id.btnBookNow);
    }

    private void loadUserProfile() {
        // Lấy thông tin từ SharedPreferences (Két sắt của Android)
        String fullName = UserSession.getUserName(this);
        String avatarUrl = UserSession.getAvatarUrl(this);

        txtWelcome.setText("Chào mẹ, " + fullName);

        // Dùng thư viện Picasso để tải ảnh Avatar từ API Python
        Picasso.get()
                .load(avatarUrl)
                .placeholder(R.drawable.ic_user_placeholder)
                .into(imgAvatar);

        // Giả lập gọi API lấy lịch tiêm sắp tới (Scheduling API)
        txtNextVaccine.setText("Phế cầu Synflorix (Mũi 2)");
        txtDaysLeft.setText("Còn 3 ngày nữa");
    }

    private void setupClickListeners() {
        // Mở màn hình Chatbot AI
        cardChatAi.setOnClickListener(v -> {
            Intent intent = new Intent(MainActivity.this, ChatActivity.class);
            startActivity(intent);
        });

        // Mở QR Code để Lễ tân quét (Tích hợp queue_manager.py)
        cardQrCheckin.setOnClickListener(v -> {
            showQrDialog();
        });

        // Tìm phòng khám gần nhất (Tích hợp map_helper.py)
        cardMap.setOnClickListener(v -> {
            startActivity(new Intent(MainActivity.this, MapActivity.class));
        });

        // Đặt lịch tiêm (Tích hợp scheduling.py)
        btnBookNow.setOnClickListener(v -> {
            Toast.makeText(this, "Đang mở danh sách vắc-xin...", Toast.LENGTH_SHORT).show();
            // Chuyển đến VaccineListActivity
        });
    }

    private void showQrDialog() {
        // Logic hiển thị một Pop-up chứa mã định danh bệnh nhân dưới dạng QR
        // Lễ tân dùng máy quét sẽ nhận được ID để gọi hàm issue_ticket() ở Backend
        Toast.makeText(this, "Đang tạo mã QR Check-in nhanh...", Toast.LENGTH_LONG).show();
    }
}package com.svms;

import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.widget.ImageView;
import android.widget.TextView;
import android.widget.Toast;
import androidx.appcompat.app.AppCompatActivity;
import androidx.cardview.widget.CardView;
import com.google.android.material.button.MaterialButton;
import com.squareup.picasso.Picasso;

/**
 * MainActivity: Màn hình Dashboard dành cho Phụ huynh
 * Chức năng: Xem lịch tiêm sắp tới, QR Check-in, Chat AI, và Tìm phòng khám.
 */
public class MainActivity extends AppCompatActivity {

    private TextView txtWelcome, txtNextVaccine, txtDaysLeft;
    private ImageView imgAvatar;
    private CardView cardQrCheckin, cardChatAi, cardHistory, cardMap;
    private MaterialButton btnBookNow;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        // 1. ÁNH XẠ VIEW (UI Mapping)
        initViews();

        // 2. KIỂM TRA ĐĂNG NHẬP (Session Check)
        // Giống như requireLogin() ở JS, nếu chưa có Token thì đá về LoginActivity
        if (!UserSession.isLoggedIn(this)) {
            startActivity(new Intent(MainActivity.this, LoginActivity.class));
            finish();
            return;
        }

        // 3. TẢI DỮ LIỆU NGƯỜI DÙNG (Dynamic Profile)
        loadUserProfile();

        // 4. GẮN SỰ KIỆN TƯƠNG TÁC (Event Listeners)
        setupClickListeners();
    }

    private void initViews() {
        txtWelcome = findViewById(R.id.txtWelcome);
        txtNextVaccine = findViewById(R.id.txtNextVaccine);
        txtDaysLeft = findViewById(R.id.txtDaysLeft);
        imgAvatar = findViewById(R.id.imgAvatar);
        cardQrCheckin = findViewById(R.id.cardQrCheckin);
        cardChatAi = findViewById(R.id.cardChatAi);
        cardHistory = findViewById(R.id.cardHistory);
        cardMap = findViewById(R.id.cardMap);
        btnBookNow = findViewById(R.id.btnBookNow);
    }

    private void loadUserProfile() {
        // Lấy thông tin từ SharedPreferences (Két sắt của Android)
        String fullName = UserSession.getUserName(this);
        String avatarUrl = UserSession.getAvatarUrl(this);

        txtWelcome.setText("Chào mẹ, " + fullName);

        // Dùng thư viện Picasso để tải ảnh Avatar từ API Python
        Picasso.get()
                .load(avatarUrl)
                .placeholder(R.drawable.ic_user_placeholder)
                .into(imgAvatar);

        // Giả lập gọi API lấy lịch tiêm sắp tới (Scheduling API)
        txtNextVaccine.setText("Phế cầu Synflorix (Mũi 2)");
        txtDaysLeft.setText("Còn 3 ngày nữa");
    }

    private void setupClickListeners() {
        // Mở màn hình Chatbot AI
        cardChatAi.setOnClickListener(v -> {
            Intent intent = new Intent(MainActivity.this, ChatActivity.class);
            startActivity(intent);
        });

        // Mở QR Code để Lễ tân quét (Tích hợp queue_manager.py)
        cardQrCheckin.setOnClickListener(v -> {
            showQrDialog();
        });

        // Tìm phòng khám gần nhất (Tích hợp map_helper.py)
        cardMap.setOnClickListener(v -> {
            startActivity(new Intent(MainActivity.this, MapActivity.class));
        });

        // Đặt lịch tiêm (Tích hợp scheduling.py)
        btnBookNow.setOnClickListener(v -> {
            Toast.makeText(this, "Đang mở danh sách vắc-xin...", Toast.LENGTH_SHORT).show();
            // Chuyển đến VaccineListActivity
        });
    }

    private void showQrDialog() {
        // Logic hiển thị một Pop-up chứa mã định danh bệnh nhân dưới dạng QR
        // Lễ tân dùng máy quét sẽ nhận được ID để gọi hàm issue_ticket() ở Backend
        Toast.makeText(this, "Đang tạo mã QR Check-in nhanh...", Toast.LENGTH_LONG).show();
    }
}