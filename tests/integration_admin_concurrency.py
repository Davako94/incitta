"""Opt-in integration test for concurrent last-admin revocation.

Run only against a disposable local Supabase database with the two dedicated
admin fixtures configured. No test is run at import time.
"""
import os
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor


class AdminConcurrencyIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.getenv("INCITTA_ALLOW_DESTRUCTIVE_ADMIN_TEST") != "yes":
            raise unittest.SkipTest("set explicit opt-in for disposable DB")
        cls.dsn = os.getenv("SUPABASE_DB_URL", "")
        cls.users = [os.getenv("INCITTA_ADMIN_TEST_USER_A", ""), os.getenv("INCITTA_ADMIN_TEST_USER_B", "")]
        if not cls.dsn or not all(cls.users) or cls.users[0] == cls.users[1]:
            raise unittest.SkipTest("SUPABASE_DB_URL and two distinct admin fixture IDs are required")
        try:
            import psycopg  # type: ignore
            cls.connect = psycopg.connect
        except ImportError:
            try:
                import psycopg2  # type: ignore
                cls.connect = psycopg2.connect
            except ImportError:
                raise unittest.SkipTest("install psycopg or psycopg2 in the test environment")

    def test_two_simultaneous_self_revocations_leave_one_admin(self):
        with self.connect(self.dsn) as conn, conn.cursor() as cur:
            cur.execute("select count(*) from public.user_roles where role='admin'")
            self.assertEqual(cur.fetchone()[0], 2, "disposable test DB must have exactly two admins")
            cur.execute("select count(*) from public.user_roles where role='admin' and user_id = any(%s::uuid[])", (self.users,))
            self.assertEqual(cur.fetchone()[0], 2, "both configured fixtures must be admins")

        barrier = threading.Barrier(2)

        def revoke_self(user_id):
            conn = self.connect(self.dsn)
            try:
                cur = conn.cursor()
                cur.execute("begin")
                cur.execute("set local role authenticated")
                cur.execute("select set_config('request.jwt.claim.role','authenticated',true)")
                cur.execute("select set_config('request.jwt.claim.sub',%s,true)", (user_id,))
                barrier.wait(timeout=10)
                cur.execute("select public.admin_set_user_role(%s,'admin',false)", (user_id,))
                conn.commit()
                return "ok"
            except Exception as exc:
                conn.rollback()
                return f"blocked: {type(exc).__name__}"
            finally:
                conn.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(revoke_self, self.users))
        self.assertEqual(sum(result == "ok" for result in outcomes), 1, outcomes)
        self.assertEqual(sum(result.startswith("blocked:") for result in outcomes), 1, outcomes)
        with self.connect(self.dsn) as conn, conn.cursor() as cur:
            cur.execute("select user_id::text from public.user_roles where role='admin'")
            survivors = [row[0] for row in cur.fetchall()]
            self.assertEqual(len(survivors), 1, survivors)
            # Restore the fixture role before exit so reruns remain predictable.
            revoked = next(user for user in self.users if user not in survivors)
            cur.execute("set local role authenticated")
            cur.execute("select set_config('request.jwt.claim.role','authenticated',true)")
            cur.execute("select set_config('request.jwt.claim.sub',%s,true)", (survivors[0],))
            cur.execute("select public.admin_set_user_role(%s,'admin',true)", (revoked,))
            conn.commit()


if __name__ == "__main__":
    unittest.main()
