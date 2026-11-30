-- Synthetic UI data for the dedicated preview database. Apply after db.sql.
-- A failed guard aborts this transaction, including when psql continues reading.
BEGIN;
DO $$
BEGIN
    IF current_database() <> 'baoqs_ui_test' THEN
        RAISE EXCEPTION 'Preview seed is restricted to database baoqs_ui_test';
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS public.units (
    id integer PRIMARY KEY,
    code varchar(64) UNIQUE NOT NULL,
    name varchar(255) NOT NULL,
    parent_id integer REFERENCES public.units(id),
    type varchar(32) NOT NULL DEFAULT 'phong_con',
    name_source varchar(16) NOT NULL DEFAULT 'manual',
    is_active boolean NOT NULL DEFAULT true,
    sort_order integer NOT NULL DEFAULT 50,
    path varchar(500) NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS public.users (
    id integer PRIMARY KEY,
    username varchar(128) UNIQUE NOT NULL,
    email varchar(255) UNIQUE NOT NULL,
    full_name varchar(255) NOT NULL,
    password_hash varchar(128) NOT NULL,
    must_change_password boolean NOT NULL DEFAULT false,
    unit_id integer REFERENCES public.units(id),
    role varchar(32) NOT NULL DEFAULT 'member',
    position varchar(128),
    phone varchar(32),
    sso_sub varchar(64),
    cds_user_id integer,
    rank varchar(64),
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamp NOT NULL DEFAULT now()
);
INSERT INTO public.units(id,code,name,type,sort_order) VALUES
    (255,'VKHCNQS','Viện Khoa học và Công nghệ quân sự','root',0),
    (23,'PHONG_QLKHCN','Phòng Quản lý Khoa học và Công nghệ','co_quan',20),
    (67,'PHONG_TM','Phòng Tham mưu','co_quan',21),
    (68,'PHONG_CT','Phòng Chính trị','co_quan',22),
    (63,'PHONG_HCKT','Phòng Hậu cần - Kỹ thuật','co_quan',23),
    (104,'PHONG_DT','Phòng Đào tạo','co_quan',24),
    (64,'BAN_TC','Ban Tài chính','co_quan',25),
    (105,'TAP_CHI','Tạp chí Nghiên cứu Khoa học và Công nghệ quân sự','co_quan',26),
    (259,'VIEN_CNTT','Viện Công nghệ thông tin - Điện tử','vien_chuyen_nganh',30),
    (24,'VIEN_TL','Viện Tên lửa','vien_chuyen_nganh',31),
    (263,'VIEN_TDH','Viện Tự động hóa','vien_chuyen_nganh',32),
    (262,'VIEN_KT','Viện Khí tài','vien_chuyen_nganh',33),
    (265,'VIEN_VL','Viện Vật liệu, Sinh học và Môi trường','vien_chuyen_nganh',34),
    (264,'VIEN_ND','Viện Công nghệ nhiệt đới','vien_chuyen_nganh',35),
    (368,'BGD','Ban Giám đốc','ban_gd',10)
ON CONFLICT DO NOTHING;

-- Hai phòng mẫu trực thuộc viện CNTT-ĐT để đối soát phân quyền cấp phòng.
INSERT INTO public.units(id,code,name,type,sort_order,parent_id) VALUES
    (9021,'TEST_DEPT_1','Phòng nghiên cứu số 1 (mẫu)','phong_con',1,259),
    (9022,'TEST_DEPT_2','Phòng nghiên cứu số 2 (mẫu)','phong_con',2,259)
ON CONFLICT DO NOTHING;
INSERT INTO public.users(id,username,email,full_name,password_hash,unit_id,role,sso_sub)
SELECT id,username,username||'@preview.invalid',full_name,'!preview-login-disabled!',unit_id,role,subject
FROM (VALUES
    (1,'demo.unit','Cán bộ mẫu đơn vị',259,'member','preview-ordinary'),
    (2,'demo.planner','Trợ lý kế hoạch mẫu',67,'member','preview-planner'),
    (3,'demo.director','Lãnh đạo mẫu',368,'member','preview-director'),
    (4,'admin','Quản trị mẫu',255,'admin','preview-admin'),
    (5,'demo.staff','Cán bộ tham mưu mẫu',67,'member','preview-staff'),
    (6,'demo.unit.sick','Cán bộ mẫu An',259,'member',NULL),
    (7,'demo.unit.leave','Cán bộ mẫu Bình',259,'member',NULL),
    (8,'demo.staff.sick','Cán bộ mẫu Chi',67,'member',NULL),
    (9,'demo.director.present','Cán bộ mẫu Dũng',368,'member',NULL),
    (10,'demo.research','Cán bộ mẫu Giang',23,'member',NULL),
    (11,'demo.politics','Cán bộ mẫu Hà',68,'member',NULL),
    (12,'demo.training','Cán bộ mẫu Khánh',104,'member',NULL),
    (13,'demo.phong','Cán bộ phòng mẫu 1',9021,'member','preview-section'),
    (14,'demo.phong2','Cán bộ phòng mẫu 2',9022,'member','preview-sibling'),
    (15,'demo.phong.officer','Cán bộ mẫu Linh',9021,'member',NULL)
) AS seed(id,username,full_name,unit_id,role,subject)
ON CONFLICT DO NOTHING;

INSERT INTO baoqs.identities(issuer,subject,user_id)
SELECT 'https://baoqs-preview.invalid',subject,user_id
FROM (VALUES
    ('preview-ordinary',1),('preview-planner',2),('preview-director',3),
    ('preview-admin',4),('preview-staff',5),('preview-section',13),('preview-sibling',14)
) AS seed(subject,user_id)
ON CONFLICT DO NOTHING;

WITH days AS (
    SELECT day::date AS day
    FROM generate_series(
        date_trunc('week',now() AT TIME ZONE 'Asia/Ho_Chi_Minh'),
        (now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date,
        interval '1 day'
    ) AS series(day)
    WHERE extract(isodow FROM day) IN (1,2)
        OR day::date=(now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date
), created AS (
    INSERT INTO baoqs.reports(unit_id,day,unit_name,reporter_id,reporter_name)
    SELECT seed.unit_id,days.day,u.name,seed.reporter_id,p.full_name
    FROM (VALUES(259,1),(67,2),(368,3),(9021,13),(9022,14)) AS seed(unit_id,reporter_id)
    CROSS JOIN days
    JOIN public.units u ON u.id=seed.unit_id
    JOIN public.users p ON p.id=seed.reporter_id
    ON CONFLICT DO NOTHING
    RETURNING unit_id,day
)
INSERT INTO baoqs.entries(unit_id,day,user_id,name,username,status)
SELECT r.unit_id,r.day,u.id,u.full_name,u.username,
    CASE
        WHEN u.id=6 THEN 'sick'
        WHEN u.id=7 THEN 'leave'
        WHEN u.id=8 AND extract(isodow FROM r.day)=2 THEN 'sick'
        ELSE 'present'
    END
FROM created r JOIN public.users u ON u.unit_id=r.unit_id AND u.is_active
WHERE u.username<>'admin'
ON CONFLICT DO NOTHING;
COMMIT;
