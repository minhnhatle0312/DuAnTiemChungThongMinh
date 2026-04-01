import math
import logging
import requests
from typing import List, Dict, Tuple

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("MapHelper")


class MapHelperService:
    """
    Module Tiện ích Bản đồ: Tìm cơ sở gần nhất, tính khoảng cách và ETA
    """

    @staticmethod
    def _haversine_distance(
        lat1: float, lon1: float, lat2: float, lon2: float
    ) -> float:
        """
        Thuật toán toán học Haversine: Tính khoảng cách (km) bề mặt hình cầu của Trái Đất.
        Rất nhanh, dùng để lọc nháp các cơ sở gần nhất trước khi gọi API chỉ đường.
        """
        R = 6371.0  # Bán kính Trái Đất tính bằng km

        # Chuyển đổi độ sang radian
        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)

        dlon = lon2_rad - lon1_rad
        dlat = lat2_rad - lat1_rad

        # Công thức Haversine
        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        distance = R * c
        return round(distance, 2)  # Làm tròn 2 chữ số thập phân (Ví dụ: 2.45 km)

    @staticmethod
    def get_driving_route_osrm(
        lat_origin: float, lon_origin: float, lat_dest: float, lon_dest: float
    ) -> dict:
        """
        Sử dụng OSRM để tính đường đi thực tế.
        """
        url = f"http://router.project-osrm.org/route/v1/driving/{lon_origin},{lat_origin};{lon_dest},{lat_dest}?overview=false"

        # Thêm header giả lập trình duyệt để chống bị máy chủ OSRM block
        headers = {"User-Agent": "SVMS_Pro_Healthcare_System/1.0"}

        try:
            response = requests.get(url, headers=headers, timeout=5)
            if response.status_code == 200:
                data = response.json()
                if data.get("routes"):
                    route = data["routes"][0]
                    distance_km = round(route["distance"] / 1000, 2)
                    duration_mins = round(route["duration"] / 60)
                    return {
                        "status": "success",
                        "driving_distance_km": distance_km,
                        "eta_minutes": duration_mins,
                    }
            elif response.status_code == 429:
                logger.warning(
                    "OSRM API báo quá tải (Too Many Requests). Chuyển về đường chim bay."
                )
                return {"status": "error", "message": "API OSRM quá tải"}

            return {
                "status": "error",
                "message": f"Lỗi OSRM: HTTP {response.status_code}",
            }
        except requests.exceptions.Timeout:
            logger.error("API OSRM phản hồi quá chậm (Timeout).")
            return {"status": "error", "message": "Hết thời gian kết nối (Timeout)"}
        except Exception as e:
            logger.error(f"Lỗi khi gọi API OSRM: {e}")
            return {"status": "error", "message": "Lỗi kết nối máy chủ bản đồ"}

    @staticmethod
    def find_nearest_clinics(
        user_lat: float, user_lon: float, clinics: List[Dict], limit: int = 3
    ) -> List[Dict]:
        """
        Hàm cốt lõi kết hợp Haversine và OSRM để tìm ra top 3 cơ sở gần nhất.
        """
        logger.info(
            f"Đang tìm cơ sở gần nhất cho tọa độ khách hàng: [{user_lat}, {user_lon}]"
        )

        results = []
        for clinic in clinics:
            # 1. Tính khoảng cách chim bay trước cho cực nhanh
            straight_dist = MapHelperService._haversine_distance(
                user_lat, user_lon, clinic["lat"], clinic["lon"]
            )

            clinic_info = {
                "clinic_id": clinic["id"],
                "clinic_name": clinic["name"],
                "address": clinic["address"],
                "straight_distance_km": straight_dist,
            }
            results.append(clinic_info)

        # 2. Sắp xếp danh sách từ gần đến xa dựa trên đường chim bay
        results.sort(key=lambda x: x["straight_distance_km"])

        # Lấy top N cơ sở gần nhất
        top_clinics = results[:limit]

        # 3. Tính toán đường đi thực tế (Lái xe) cho Top 3 cơ sở này
        for clinic in top_clinics:
            # Tìm lại tọa độ đích từ list gốc
            dest_clinic = next(
                item for item in clinics if item["id"] == clinic["clinic_id"]
            )

            # Gọi API OSRM
            route_info = MapHelperService.get_driving_route_osrm(
                user_lat, user_lon, dest_clinic["lat"], dest_clinic["lon"]
            )

            if route_info["status"] == "success":
                clinic["driving_distance_km"] = route_info["driving_distance_km"]
                clinic["eta_minutes"] = route_info["eta_minutes"]
                clinic["map_direction_message"] = (
                    f"Cách {route_info['driving_distance_km']} km (Khoảng {route_info['eta_minutes']} phút lái xe)"
                )
            else:
                clinic["map_direction_message"] = (
                    f"Cách {clinic['straight_distance_km']} km (Đường chim bay)"
                )

        return top_clinics


# ==========================================
# KHU VỰC TEST NHANH
# ==========================================
if __name__ == "__main__":
    map_service = MapHelperService()

    # 1. Giả lập Database chứa danh sách các phòng khám của Hệ thống
    db_clinics = [
        {
            "id": "CS01",
            "name": "SVMS Quận 1",
            "address": "Lê Duẩn, Q.1, TP.HCM",
            "lat": 10.7811,
            "lon": 106.6991,
        },
        {
            "id": "CS02",
            "name": "SVMS Gò Vấp",
            "address": "Quang Trung, Gò Vấp, TP.HCM",
            "lat": 10.8385,
            "lon": 106.6661,
        },
        {
            "id": "CS03",
            "name": "SVMS Dĩ An",
            "address": "Nguyễn An Ninh, Dĩ An, Bình Dương",
            "lat": 10.9126,
            "lon": 106.7583,
        },
        {
            "id": "CS04",
            "name": "SVMS Thủ Đức",
            "address": "Võ Văn Ngân, Thủ Đức, TP.HCM",
            "lat": 10.8505,
            "lon": 106.7562,
        },
    ]

    # 2. Giả lập tọa độ GPS của người dùng (Ví dụ: Khách đang đứng ở Làng Đại học Quốc gia, Dĩ An)
    # App Java/Điện thoại sẽ lấy tọa độ này gửi lên Backend
    user_current_lat = 10.8700
    user_current_lon = 106.8020

    print("\n📍 ĐANG TÌM PHÒNG KHÁM GẦN NHẤT...")
    nearest_clinics = map_service.find_nearest_clinics(
        user_current_lat, user_current_lon, db_clinics, limit=2
    )

    for i, clinic in enumerate(nearest_clinics, 1):
        print(f"\n[{i}] {clinic['clinic_name']}")
        print(f"    Địa chỉ: {clinic['address']}")
        print(f"    Đường đi: {clinic.get('map_direction_message')}")

    # Bạn sẽ thấy kết quả gợi ý Dĩ An và Thủ Đức vì nó gần nhất, và báo luôn số phút lái xe!
