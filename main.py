from typing import List, Optional

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel

app = FastAPI(title="Student Course Management API")

# ---------------------------------------------------------------------------
# Dữ liệu mẫu trong bộ nhớ (đóng vai trò "cơ sở dữ liệu" cho bài tập)
# ---------------------------------------------------------------------------
departments = [
    {"id": 1, "name": "Công nghệ thông tin"},
    {"id": 2, "name": "Kinh doanh"},
]

students = [
    {"id": 1, "full_name": "Nguyễn Văn An", "status": "ACTIVE", "department_id": 1},
    {"id": 2, "full_name": "Trần Thị Bình", "status": "INACTIVE", "department_id": 2},
]

courses = [
    {"id": 1, "name": "FastAPI Basic", "status": "OPEN"},
    {"id": 2, "name": "Python Foundation", "status": "OPEN"},
    {"id": 3, "name": "Java Legacy", "status": "CLOSED"},
]

enrollments = [
    {"id": 1, "student_id": 1, "course_id": 1},
]


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class EnrollmentCreate(BaseModel):
    student_id: int
    course_id: int


class EnrollmentResponse(BaseModel):
    id: int
    student_id: int
    course_id: int


class DepartmentResponse(BaseModel):
    id: int
    name: str


class CourseResponse(BaseModel):
    id: int
    name: str
    status: str


class StudentDetailResponse(BaseModel):
    id: int
    full_name: str
    status: str
    department: Optional[DepartmentResponse]
    courses: List[CourseResponse]


# ---------------------------------------------------------------------------
# Hàm hỗ trợ tra cứu trong danh sách in-memory
# ---------------------------------------------------------------------------
def find_student(student_id: int) -> Optional[dict]:
    return next((s for s in students if s["id"] == student_id), None)


def find_department(department_id: int) -> Optional[dict]:
    return next((d for d in departments if d["id"] == department_id), None)


def find_course(course_id: int) -> Optional[dict]:
    return next((c for c in courses if c["id"] == course_id), None)


# ---------------------------------------------------------------------------
# PHẦN 2: API lấy chi tiết sinh viên
# ---------------------------------------------------------------------------
@app.get(
    "/students/{student_id}",
    response_model=StudentDetailResponse,
)
def get_student_detail(student_id: int):
    # 1. Tìm sinh viên theo student_id
    student = find_student(student_id)
    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sinh viên không tồn tại",
        )

    # 2. Tìm phòng ban của sinh viên thông qua department_id
    department = find_department(student["department_id"])

    # 3. Tìm các đăng ký của sinh viên trong enrollments
    student_enrollments = [
        e for e in enrollments if e["student_id"] == student_id
    ]

    # 4. Từ danh sách đăng ký, lấy thông tin các khóa học tương ứng
    student_courses = [
        course
        for e in student_enrollments
        if (course := find_course(e["course_id"])) is not None
    ]

    # 5. Trả về thông tin sinh viên, phòng ban và danh sách khóa học
    return {
        "id": student["id"],
        "full_name": student["full_name"],
        "status": student["status"],
        "department": department,
        "courses": student_courses,
    }


# ---------------------------------------------------------------------------
# PHẦN 3: API đăng ký khóa học
# ---------------------------------------------------------------------------
@app.post(
    "/enrollments",
    response_model=EnrollmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_enrollment(data: EnrollmentCreate):
    # 1. Sinh viên có tồn tại không
    student = find_student(data.student_id)
    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sinh viên không tồn tại",
        )

    # 2. Khóa học có tồn tại không
    course = find_course(data.course_id)
    if course is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Khóa học không tồn tại",
        )

    # 3. Sinh viên có trạng thái ACTIVE không
    if student["status"] != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sinh viên không ở trạng thái hoạt động (ACTIVE)",
        )

    # 4. Khóa học có trạng thái OPEN không
    if course["status"] != "OPEN":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Khóa học hiện không mở đăng ký",
        )

    # 5. Sinh viên đã đăng ký khóa học này chưa
    already_enrolled = any(
        e["student_id"] == data.student_id and e["course_id"] == data.course_id
        for e in enrollments
    )
    if already_enrolled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sinh viên đã đăng ký khóa học này",
        )

    # 6. Tất cả điều kiện hợp lệ -> tạo đăng ký mới và thêm vào enrollments
    new_id = max((e["id"] for e in enrollments), default=0) + 1
    new_enrollment = {
        "id": new_id,
        "student_id": data.student_id,
        "course_id": data.course_id,
    }
    enrollments.append(new_enrollment)

    return new_enrollment