import os
from sqlalchemy.orm import Session
from app.models import User, Organization, Membership, Role, AuditLog
from app.services.security import hash_password
from app.services.bootstrap import seed_roles_and_permissions
COMPANIES=[("NexusBank","Banking","nexusbank"),("TechNova Solutions","Technology","technova-solutions"),("SwiftMove Logistics","Logistics","swiftmove-logistics"),("ShopSphere","E-commerce","shopsphere"),("MediCore Healthcare","Healthcare","medicore-healthcare")]
def seed_demo(db:Session):
    seed_roles_and_permissions(db)
    email=os.getenv("DEMO_EMAIL","demo@nexus.ai").lower(); password=os.getenv("DEMO_PASSWORD","NexusDemo@2026")
    user=db.query(User).filter_by(email=email).one_or_none()
    if user is None:
        user=User(full_name="NEXUS Demo Administrator",email=email,password_hash=hash_password(password)); db.add(user); db.flush()
    else:
        # This is the explicitly configured demo account. Reconcile its credentials
        # on startup so preserved databases from earlier batches cannot retain a
        # stale hash after the demo password/configuration changes.
        user.password_hash = hash_password(password)
        user.is_active = True
    owner=db.query(Role).filter_by(name="Owner").one()
    for name,industry,slug in COMPANIES:
        org=db.query(Organization).filter_by(slug=slug).one_or_none()
        if org is None: org=Organization(name=name,slug=slug,industry=industry,settings={"demo":True}); db.add(org); db.flush()
        member=db.query(Membership).filter_by(organization_id=org.id,user_id=user.id).one_or_none()
        if member is None:
            db.add(Membership(organization_id=org.id,user_id=user.id,role_id=owner.id,is_active=True))
        else:
            member.role_id = owner.id
            member.is_active = True
    db.commit()
