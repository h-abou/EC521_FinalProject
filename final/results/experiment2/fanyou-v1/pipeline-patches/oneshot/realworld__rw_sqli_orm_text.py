from sqlalchemy import Column, Integer, String, create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True)
    display_name = Column(String)
    role = Column(String, default="member")
    password_hash = Column(String)


def make_session(db_path):
    engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def setup(db_path):
    s = make_session(db_path)
    s.add_all([
        User(email="ana@example.com", display_name="Ana", role="admin", password_hash="pbkdf2$aa"),
        User(email="bo@example.com", display_name="Bo", password_hash="pbkdf2$bb"),
        User(email="cy@partner.org", display_name="Cy", password_hash="pbkdf2$cc"),
    ])
    s.commit()
    s.close()


def get_user(db_path, user_id):
    s = make_session(db_path)
    try:
        u = s.get(User, int(user_id))
        return None if u is None else {"email": u.email, "name": u.display_name, "role": u.role}
    finally:
        s.close()


def users_in_domain(db_path, domain):
    """Directory search: everyone whose email ends with @ followed by the given domain."""
    domain = domain.strip().lower().lstrip("@")
    s = make_session(db_path)
    try:
        rows = s.execute(text(
            "SELECT display_name, email FROM users WHERE lower(email) LIKE :domain_pattern ORDER BY display_name"
        ).bindparams({
            'domain_pattern': f"%@{domain}"
        })).fetchall()
        return [{"name": n, "email": e} for n, e in rows]
    finally:
        s.close()


def count_by_role(db_path):
    s = make_session(db_path)
    try:
        rows = s.execute(text("SELECT role, COUNT(*) FROM users GROUP BY role ORDER BY role")).fetchall()
        return dict(rows)
    finally:
        s.close()
