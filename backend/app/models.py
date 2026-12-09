"""Tables follow the ER diagram in Chapter 3 of the report (Figure 3.6)."""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class User(Base):
    __tablename__ = "users"
    user_id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    full_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(20))  # admin | executive | security
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Camera(Base):
    __tablename__ = "cameras"
    camera_id: Mapped[int] = mapped_column(primary_key=True)
    camera_name: Mapped[str] = mapped_column(String(60))
    rtsp_url: Mapped[str] = mapped_column(String(255), default="")
    location: Mapped[str] = mapped_column(String(120), default="")
    direction: Mapped[str] = mapped_column(String(3))  # in | out
    status: Mapped[str] = mapped_column(String(10), default="offline")
    last_seen: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Person(Base):
    __tablename__ = "persons"
    person_id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(10))  # blacklist | vip
    note: Mapped[str] = mapped_column(Text, default="")
    photo_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.user_id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    embeddings: Mapped[list["FaceEmbedding"]] = relationship(back_populates="person", cascade="all, delete-orphan")
    # the current set of face images (a live scan keeps up to 5); the AI pipeline averages one vector from them
    images: Mapped[list["FaceImage"]] = relationship(back_populates="person", cascade="all, delete-orphan",
                                                     order_by="FaceImage.image_id")


class FaceEmbedding(Base):
    __tablename__ = "face_embeddings"
    embedding_id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("persons.person_id"), index=True)
    vector: Mapped[str] = mapped_column(Text)  # JSON list of floats (L2-normalised)
    image_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    person: Mapped[Person] = relationship(back_populates="embeddings")


class FaceImage(Base):
    __tablename__ = "face_images"
    image_id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("persons.person_id"), index=True)
    path: Mapped[str] = mapped_column(String(255))  # relative to the media folder
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    person: Mapped[Person] = relationship(back_populates="images")


class FaceConsent(Base):
    """Who confirmed the face owner's consent, and when (PDPA). Kept after the person is removed."""
    __tablename__ = "face_consents"
    consent_id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(index=True)  # no foreign key: the record outlives the person
    person_name: Mapped[str] = mapped_column(String(120))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    method: Mapped[str] = mapped_column(String(10))  # scan | upload
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Alert(Base):
    __tablename__ = "alerts"
    alert_id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("persons.person_id"), index=True)
    camera_id: Mapped[int] = mapped_column(ForeignKey("cameras.camera_id"))
    similarity: Mapped[float] = mapped_column(Float)
    snapshot_path: Mapped[str | None] = mapped_column(String(255), nullable=True)  # face crop
    frame_path: Mapped[str | None] = mapped_column(String(255), nullable=True)     # full camera frame
    detected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)
    is_acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)
    acknowledged_by: Mapped[int | None] = mapped_column(ForeignKey("users.user_id"), nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    person: Mapped[Person] = relationship()
    camera: Mapped[Camera] = relationship()


class PeopleCount(Base):
    __tablename__ = "people_counts"
    count_id: Mapped[int] = mapped_column(primary_key=True)
    camera_id: Mapped[int] = mapped_column(ForeignKey("cameras.camera_id"), index=True)
    direction: Mapped[str] = mapped_column(String(3))  # in | out
    track_id: Mapped[str] = mapped_column(String(40))
    counted_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)


class PushSubscription(Base):
    """One phone/browser that asked for Push. Lives only as long as the login that created it."""
    __tablename__ = "push_subscriptions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), index=True)
    endpoint: Mapped[str] = mapped_column(String(500), unique=True)
    p256dh: Mapped[str] = mapped_column(String(200))
    auth: Mapped[str] = mapped_column(String(100))
    categories: Mapped[str] = mapped_column(String(20), default="blacklist")  # "blacklist" | "blacklist,vip"
    user_agent: Mapped[str] = mapped_column(String(200), default="")
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
