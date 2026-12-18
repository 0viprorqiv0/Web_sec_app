\set ON_ERROR_STOP on
BEGIN;
ALTER TABLE student
  ADD COLUMN IF NOT EXISTS role text NOT NULL DEFAULT 'student' CHECK(role IN ('student','admin')),
  ADD COLUMN IF NOT EXISTS active boolean NOT NULL DEFAULT true,
  ADD COLUMN IF NOT EXISTS full_name text NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS email text NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS class_name text NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS major text NOT NULL DEFAULT '';
UPDATE student SET full_name=CASE student_code WHEN 'SV001' THEN 'Nguyễn Minh Anh'
    ELSE 'Trần Hoàng Nam' END, email=lower(student_code)||'@example.edu',
    class_name='ATTT-K19',major='An toàn thông tin'
WHERE student_code IN ('SV001','SV002') AND full_name='';
ALTER TABLE section
  ADD COLUMN IF NOT EXISTS credits int NOT NULL DEFAULT 3 CHECK(credits BETWEEN 1 AND 20),
  ADD COLUMN IF NOT EXISTS opened boolean NOT NULL DEFAULT true;

-- Keep the original display label for pre-existing receipts and clients.
ALTER TABLE section
  ADD COLUMN IF NOT EXISTS weekday smallint GENERATED ALWAYS AS
    (substring(time_slot,5,1)::smallint) STORED,
  ADD COLUMN IF NOT EXISTS start_minute integer GENERATED ALWAYS AS
    (substring(time_slot,9,2)::int*60 + substring(time_slot,12,2)::int) STORED,
  ADD COLUMN IF NOT EXISTS end_minute integer GENERATED ALWAYS AS
    (substring(time_slot,17,2)::int*60 + substring(time_slot,20,2)::int) STORED;
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_constraint WHERE conrelid='section'::regclass AND conname='valid_slot') THEN
    ALTER TABLE section ADD CONSTRAINT valid_slot CHECK (
      time_slot ~ '^Thứ [2-7] · [0-9]{2}:[0-5][0-9] – [0-9]{2}:[0-5][0-9]$'
      AND start_minute>=420 AND start_minute<end_minute AND end_minute<=1050);
  END IF;
END $$;

INSERT INTO section(course_code,title,time_slot,capacity) VALUES
('IT304','Mật mã học','Thứ 3 · 09:45 – 11:45',30),
('IT305','Điện toán đám mây','Thứ 5 · 13:30 – 15:30',25),
('IT306','Hệ điều hành','Thứ 2 · 07:30 – 09:30',30),
('IT307','Lập trình mạng','Thứ 7 · 07:30 – 09:30',30),
('IT308','Cấu trúc dữ liệu và giải thuật','Thứ 3 · 13:30 – 15:30',30)
ON CONFLICT DO NOTHING;

CREATE TABLE IF NOT EXISTS activity (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  happened timestamptz NOT NULL DEFAULT clock_timestamp(),
  actor uuid NOT NULL REFERENCES student,
  action text NOT NULL,
  target text NOT NULL,
  outcome text NOT NULL,
  section_id uuid REFERENCES section,
  receipt uuid,
  branch text,
  elapsed int,
  detail jsonb
);
ALTER TABLE activity
  ADD COLUMN IF NOT EXISTS request_id text CHECK (request_id ~ '^[a-zA-Z0-9_@-]{1,64}$'),
  ADD COLUMN IF NOT EXISTS schema_version smallint NOT NULL DEFAULT 1,
  ADD COLUMN IF NOT EXISTS source text NOT NULL DEFAULT 'legacy';
CREATE INDEX IF NOT EXISTS activity_time ON activity(happened DESC,id DESC);
CREATE INDEX IF NOT EXISTS registration_time ON activity(happened DESC,id DESC) WHERE section_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS activity_actor ON activity(actor,id DESC);
CREATE INDEX IF NOT EXISTS activity_course ON activity(section_id,id DESC);
CREATE UNIQUE INDEX IF NOT EXISTS first_receipt ON activity(receipt)
  WHERE action='Đăng ký' AND outcome='Thành công';
CREATE OR REPLACE FUNCTION backfill_receipts() RETURNS void
LANGUAGE sql SET search_path=pg_catalog,pg_temp AS $$
  INSERT INTO public.activity(happened,actor,action,target,outcome,section_id,receipt,detail,source)
  SELECT created_at,student_id,'Đăng ký',course_code,'Thành công',section_id,receipt_id,to_jsonb(c),'enrollment'
  FROM public.enrollment e JOIN public.section c ON c.id=e.section_id
  WHERE NOT EXISTS (SELECT FROM public.activity a WHERE a.receipt=e.receipt_id
    AND a.action='Đăng ký' AND a.outcome='Thành công')
  ON CONFLICT DO NOTHING;
$$;
REVOKE ALL ON FUNCTION backfill_receipts() FROM PUBLIC;
SELECT backfill_receipts();
GRANT SELECT, INSERT ON activity TO portal_a,portal_b;

-- Aggregate once per committed event, including cancellations. Both branches share this state.
CREATE TABLE IF NOT EXISTS registration_totals (
  singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
  revision bigint NOT NULL, requests bigint NOT NULL, successful bigint NOT NULL,
  full_count bigint NOT NULL, cancelled bigint NOT NULL
);
INSERT INTO registration_totals(revision,requests,successful,full_count,cancelled)
SELECT count(*),count(*) FILTER (WHERE action='Đăng ký'),
       count(*) FILTER (WHERE action='Đăng ký' AND outcome='Thành công'),
       count(*) FILTER (WHERE action='Đăng ký' AND outcome='Đã hết chỗ'),
       count(*) FILTER (WHERE action='Hủy đăng ký')
FROM activity WHERE section_id IS NOT NULL
ON CONFLICT DO NOTHING;
GRANT SELECT ON registration_totals TO portal_a,portal_b;
CREATE OR REPLACE FUNCTION count_registration() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
  UPDATE public.registration_totals SET revision=revision+1,
    requests=requests+(NEW.action='Đăng ký')::int,
    successful=successful+(NEW.action='Đăng ký' AND NEW.outcome='Thành công')::int,
    full_count=full_count+(NEW.action='Đăng ký' AND NEW.outcome='Đã hết chỗ')::int,
    cancelled=cancelled+(NEW.action='Hủy đăng ký')::int;
  RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION count_registration() FROM PUBLIC;
CREATE OR REPLACE TRIGGER count_registration AFTER INSERT ON activity
FOR EACH ROW WHEN (NEW.section_id IS NOT NULL) EXECUTE FUNCTION count_registration();

-- Fixed window shared by both portals. Only known accounts allocate rows.
CREATE TABLE IF NOT EXISTS auth_window (
  account uuid PRIMARY KEY REFERENCES student,
  started timestamptz NOT NULL,
  attempts int NOT NULL
);
CREATE OR REPLACE FUNCTION allow_attempt(account_id uuid) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
  INSERT INTO public.auth_window AS w VALUES(account_id,now(),1)
  ON CONFLICT(account) DO UPDATE SET
    attempts=CASE WHEN w.started<=now()-interval '1 minute' THEN 1 ELSE w.attempts+1 END,
    started=CASE WHEN w.started<=now()-interval '1 minute' THEN now() ELSE w.started END
    WHERE w.attempts<10 OR w.started<=now()-interval '1 minute';
  RETURN FOUND;
END $$;
REVOKE ALL ON FUNCTION allow_attempt(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION allow_attempt(uuid) TO portal_a,portal_b;

-- Restrict mutations to a validated session and fixed operations.
CREATE OR REPLACE FUNCTION portal_change(k text, op text, data jsonb)
RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE
  u public.student%ROWTYPE;
  sid uuid := (data->>'id')::uuid;
  code text := data->>'code';
  pass text := data->>'password';
BEGIN
  SELECT s.* INTO u FROM public.app_session a JOIN public.student s ON a.student_id=s.id
    WHERE token_hash=k AND expires_at>now() AND s.active;
  IF NOT FOUND THEN RETURN false; END IF;
  IF op='password' AND octet_length(pass) BETWEEN 8 AND 72 THEN
    UPDATE public.student SET password_hash=public.crypt(pass,public.gen_salt('bf',11))
      WHERE id=u.id AND password_hash=public.crypt(data->>'current',password_hash);
    IF NOT FOUND THEN RETURN false; END IF;
    DELETE FROM public.app_session WHERE student_id=u.id AND token_hash<>k;
    RETURN true;
  END IF;
  IF op='cancel' AND u.role='student' THEN
    DELETE FROM public.enrollment e USING public.section c WHERE e.student_id=u.id
      AND e.receipt_id=sid AND c.id=e.section_id AND c.opened;
    RETURN FOUND;
  END IF;
  IF u.role<>'admin' THEN RETURN false; END IF;
  IF op='student' THEN
    IF sid IS NULL AND octet_length(pass) BETWEEN 8 AND 72 AND code LIKE 'SV%' THEN
      INSERT INTO public.student(student_code,password_hash,full_name,email,class_name,major)
      VALUES (code,public.crypt(pass,public.gen_salt('bf',11)),data->>'name',data->>'email',data->>'class',data->>'major');
    ELSE
      UPDATE public.student SET full_name=data->>'name', email=data->>'email',class_name=data->>'class',
          major=data->>'major',active=(data->>'active')::boolean
        WHERE id=sid AND role='student' AND student_code=code;
      IF NOT FOUND THEN RETURN false; END IF;
      IF NOT (data->>'active')::boolean THEN DELETE FROM public.app_session WHERE student_id=sid; END IF;
    END IF;
    RETURN true;
  ELSIF op='course' THEN
    IF sid IS NULL THEN
      INSERT INTO public.section(course_code,title,time_slot,capacity,credits,opened)
      VALUES(code,data->>'title',data->>'slot',(data->>'capacity')::int,(data->>'credits')::int,(data->>'opened')::boolean);
    ELSE
      PERFORM 1 FROM public.section WHERE id=sid FOR UPDATE;
      IF (data->>'capacity')::int < (SELECT count(*) FROM public.enrollment WHERE section_id=sid) THEN RETURN false; END IF;
      UPDATE public.section SET title=data->>'title',time_slot=data->>'slot',capacity=(data->>'capacity')::int,
        credits=(data->>'credits')::int,opened=(data->>'opened')::boolean
        WHERE id=sid AND course_code=code;
    END IF;
    RETURN FOUND;
  ELSIF op IN ('reset','restore') THEN
    PERFORM pg_advisory_xact_lock(491,1);
    PERFORM 1 FROM public.section WHERE course_code IN ('IT101','IT205','IT303') ORDER BY id FOR UPDATE;
    DELETE FROM public.enrollment e USING public.student s, public.section c
      WHERE s.id=e.student_id AND c.id=e.section_id AND s.student_code IN ('SV001','SV002')
      AND (c.course_code='IT303' OR (op='restore' AND c.course_code IN ('IT101','IT205')
        AND (student_code,course_code) NOT IN (('SV001','IT101'),('SV002','IT205'))));
    IF op='restore' THEN
      IF EXISTS (SELECT 1 FROM public.enrollment e JOIN public.section c ON c.id=e.section_id WHERE c.course_code='IT303')
        THEN RAISE EXCEPTION 'Other enrollment' USING ERRCODE='23514'; END IF;
      UPDATE public.section SET capacity=1,opened=true WHERE course_code='IT303';
      INSERT INTO public.enrollment(student_id,section_id)
      SELECT s.id,c.id FROM public.student s CROSS JOIN public.section c
        WHERE (student_code,course_code) IN (('SV001','IT101'),('SV002','IT205'))
        ON CONFLICT DO NOTHING;
      IF EXISTS (SELECT 1 FROM public.section c WHERE c.capacity <
        (SELECT count(*) FROM public.enrollment e WHERE e.section_id=c.id)) THEN RAISE EXCEPTION 'Capacity' USING ERRCODE='23514'; END IF;
      IF EXISTS (SELECT FROM public.enrollment a JOIN public.enrollment b ON a.student_id=b.student_id
        AND a.section_id<>b.section_id JOIN public.section x ON x.id=a.section_id JOIN public.section y ON y.id=b.section_id
        WHERE x.weekday=y.weekday AND x.start_minute<y.end_minute AND y.start_minute<x.end_minute
        AND x.course_code IN ('IT101','IT205') AND a.student_id IN
          (SELECT id FROM public.student WHERE student_code IN ('SV001','SV002')))
        THEN RAISE EXCEPTION 'Schedule conflict' USING ERRCODE='23514'; END IF;
      PERFORM public.backfill_receipts();
    END IF;
    RETURN true;
  END IF;
  RETURN false;
END $$;
REVOKE ALL ON FUNCTION portal_change(text,text,jsonb) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION portal_change(text,text,jsonb) TO portal_a,portal_b;
COMMIT;
