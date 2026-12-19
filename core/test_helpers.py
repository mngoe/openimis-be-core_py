from core.models import (
    Officer,
    InteractiveUser,
    User,
    TechnicalUser,
    Language,
    Role,
    RoleRight,
    filter_validity
)
from django.core.cache import cache
from core.models.openimis_graphql_test_case import openIMISGraphQLTestCase
from core.services.userServices import create_or_update_officer_villages
from core.services import create_or_update_user_roles
from location.models import Location
from  uuid import uuid4
import json
import datetime
from core.utils import collect_all_gql_permissions, set_current_user
from functools import lru_cache

def create_test_officer(valid=True, custom_props={}, villages = []):

    code = custom_props.pop('code', None)
    uuid = custom_props.pop('uuid', None)
    qs_eo = Officer.objects
    eo = None
    data = {
            "code":  code or "TSTOFF",
            "uuid":uuid,
            "last_name": "Officer",
            "other_names": "Test",
            "validity_to": None if valid else "2019-06-01",
            "audit_user_id": -1,
            "phone": "0000110100",
            **(custom_props if custom_props else {})
        }
    if code:
        qs_eo = qs_eo.filter(code=code)
    if uuid:
        qs_eo = qs_eo.filter(uuid=uuid)
    eo = None        
    if code or uuid:
        eo = qs_eo.first()
    if eo:
        data['uuid']=eo.uuid
        eo.update(data)
    else:
        data['uuid']=uuid4()
        eo =   Officer.objects.create(**data)
    if villages == []:
        villages == Location.objects.filter(*filter_validity(), type = 'V').first()
    if eo:
        result = create_or_update_officer_villages(eo, [v.id for v in villages], 1)
        return eo

def create_test_interactive_user(username='TestInteractiveTest', password="S\\:\\/pe®Pąßw0rd""", roles=None,
                                 custom_props=None):
    if custom_props is None:
        custom_props = {}
    else:
        custom_props = {k: v for k, v in custom_props.items() if hasattr(InteractiveUser, k)}
    if roles is None:
        roles = [7, 1, 2, 3, 4, 5, 6]
    user = None
    i_user = InteractiveUser.objects.filter(login_name=username).first()
    
    if i_user:
        # TODO add custom prop to existing user
        user = User.objects.filter(i_user=i_user).first()
    else:
        user = User.objects.filter(
            username=username,
        ).first()
        user = User.objects.filter(
            username=username,
        ).select_related('i_user').first()
        if user and hasattr(user, 'i_user') and user.i_user is not None:
            i_user = user.i_user
        else:
            i_user = InteractiveUser.objects.create(
                **{
                    "language_id": "en",
                    "last_name": "TestLastName",
                    "other_names": "Test Other Names",
                    "login_name": username,
                    "audit_user_id": -1,
                    "role_id": roles[0],
                    **custom_props
                }
            )
   
    if not user:
        user = User.objects.create(
            username=username,
            i_user=i_user,
        )
    i_user.set_password(password)
    i_user.save()
    create_or_update_user_roles(i_user, roles, None)
    return user


def create_test_technical_user(
        username='TestAdminTechnicalTest', password="S\/pe®Pąßw0rd""", super_user=False,
        custom_tech_user_props={}, custom_core_user_props={}):
    custom_tech_user_props['password'] = password
    t_user, t_user_created = TechnicalUser.objects.get_or_create(
        **{
            "username": username,
            "email": "test_tech_user@openimis.org",
            "is_staff": super_user,
            "is_superuser": super_user,
            **(custom_tech_user_props)
        }
    )
    # Just for safety and retrieving the User because TechnicalUser will automatically create its User
    custom_core_user_props['password'] = password
    core_user, core_user_created = User.objects.get_or_create(
        username=username,
        t_user=t_user,
        **(custom_core_user_props)
    )
    return core_user

def compare_dicts(dict1, dict2):
    def recursive_compare(obj1, obj2):
        if isinstance(obj1, dict) and isinstance(obj2, dict):
            # Check keys
            if set(obj1.keys()) != set(obj2.keys()):
                return False

            # Recursively compare values
            for key in obj1.keys():
                if not recursive_compare(obj1[key], obj2[key]):
                    return False

            return True
        elif isinstance(obj1, list) and isinstance(obj2, list):
            # Check list length
            if len(obj1) != len(obj2):
                return False

            # Recursively compare list elements
            for item1, item2 in zip(obj1, obj2):
                if not recursive_compare(item1, item2):
                    return False

            return True
        elif isinstance(obj1 , (float, int)) or (isinstance(obj1, str) and obj1.isnumeric()) \
                and isinstance(obj2 , (float, int)) or (isinstance(obj2, str) and obj2.isnumeric()):
            # Compare floating-point numbers with a tolerance for decimal precision
            return round(float(obj1), 2) == round(float(obj2), 2)

        # Compare other types directly
        return obj1 == obj2

    return recursive_compare(dict1, dict2)


def AssertMutation(test_obj,mutation_uuid, token ):
    return openIMISGraphQLTestCase().get_mutation_result(mutation_uuid, token)

def resolve_perm_right_ids(perm_names):
    """Resolve DEFAULT_CFG permission names to integer right IDs."""
    permissions_dict = collect_all_gql_permissions()
    flat_perms = {}
    for app_perms in permissions_dict.values():
        for perm_name, perm_ids in app_perms.items():
            flat_perms[perm_name] = perm_ids

    right_ids = []
    for perm_name in perm_names:
        if perm_name not in flat_perms:
            raise Exception(f"Permission {perm_name} not found")
        right_ids.extend(int(pid) for pid in flat_perms[perm_name])
    return list(set(right_ids))

def _sync_role_rights(role, right_ids):
    existing = set(
        RoleRight.objects.filter(role=role, *RoleRight.filter_validity()).values_list(
            "right_id", flat=True
        )
    )
    desired = set(int(rid) for rid in right_ids)
    if existing == desired:
        return
    RoleRight.objects.filter(role=role).delete()
    now = datetime.datetime.now()
    for right_id in desired:
        RoleRight.objects.create(
            role=role,
            right_id=right_id,
            audit_user_id=-1,
            validity_from=now,
        )
    cache.clear()

def create_test_role(perm_names=[], name=None, is_system=0, is_blocked=False, custom_props=None):
    """
    Create a test role with permissions specified by name as they appear in the module DEFAULT config.

    Args:
        perm_names: List of permission names (e.g., ["gql_query_roles_perms", "gql_mutation_create_roles_perms"])
        name: Optional role name, defaults to "TestRole"
        is_system: System role flag (default 0 for non-system)
        is_blocked: Whether role is blocked (default False)
        custom_props: Additional properties for the role

    Returns:
        Role object
    """
    if custom_props is None:
        custom_props = {}
    else:
        custom_props = {k: v for k, v in custom_props.items() if hasattr(Role, k)}

    if name is None:
        name = "TestRole"

    existing_role = Role.objects.filter(name=name, *Role.filter_validity()).first()
    if existing_role:
        if perm_names:
            _sync_role_rights(existing_role, resolve_perm_right_ids(perm_names))
        return existing_role

    right_ids = resolve_perm_right_ids(perm_names) if perm_names else []
    role_data = {
        "name": name,
        "is_system": is_system,
        "is_blocked": is_blocked,
        "audit_user_id": -1,
        "validity_from": datetime.datetime.now(),
        **custom_props,
    }

    role = Role.objects.create(**role_data)
    cache.clear()
    _sync_role_rights(role, right_ids)
    return role

ADMIN_ROLE_NAME = "IMIS Administrator"

def create_admin_role(name=ADMIN_ROLE_NAME, is_system=0, is_blocked=False, custom_props=None):
    """The administrator role, carrying every right the modules declare.

    It used to be created with no right at all and IsSystem=64, which was
    enough: that label alone made its holders superusers. It no longer does,
    so the role now declares what a seeded administrator role holds - the
    rights are what grants the access, as for any other role.
    """
    return create_test_role(
        list(all_declared_perm_names()),
        name=name,
        is_system=Role.IMIS_ADMINISTRATOR,
        is_blocked=is_blocked,
        custom_props=custom_props,
    )

@lru_cache(maxsize=1)
def all_declared_perm_names():
    """Every ``*_perms`` name the installed modules declare.

    Cached: the declarations are fixed once every ``AppConfig.ready()`` has
    run, and this is on the path of every test user the helpers build.
    """
    names = set()
    for app_perms in collect_all_gql_permissions().values():
        names.update(app_perms)
    return tuple(sorted(names))

def create_medical_officer_role():
    """
    Create the Medical Officer role with specific permissions.
    This role should have permissions for claims and claim history reports.
    """
    medical_officer_perms = [
        "gql_query_claims_perms",
        "gql_mutation_create_claims_perms",
        "gql_mutation_update_claims_perms",
        "gql_mutation_submit_claims_perms",
        "gql_mutation_process_claims_perms",
        "gql_reports_claim_history_report_perms",
    ]
    return create_test_role(perm_names=medical_officer_perms, name="MedicalOfficer", is_system=16)
