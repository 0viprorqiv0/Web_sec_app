-- Compare complete rows without writing student records or password hashes to the console.
-- Use a bounded-memory, order-independent checksum for accidental restore differences.
SELECT 'student',count(*),bit_xor(hashtextextended(to_jsonb(s)::text,0)) FROM student s
UNION ALL SELECT 'section',count(*),bit_xor(hashtextextended(to_jsonb(c)::text,0)) FROM section c
UNION ALL SELECT 'enrollment',count(*),bit_xor(hashtextextended(to_jsonb(e)::text,0)) FROM enrollment e
UNION ALL SELECT 'activity',count(*),bit_xor(hashtextextended(to_jsonb(a)::text,0)) FROM activity a
UNION ALL SELECT 'registration_totals',count(*),bit_xor(hashtextextended(to_jsonb(t)::text,0)) FROM registration_totals t
ORDER BY 1;
