import uuid
import json
from importlib import import_module
from typing import Type, Dict, Any

import jsonschema

import core
import ast
import graphene
from django.apps import AppConfig
from django.conf import settings
from django.http import FileResponse
from django.db import models
from django.db.models import ForeignKey, Func, Q, UUIDField
from django.utils.translation import gettext as _
import logging
import threading
from django.apps import apps
from django.core.cache import caches
from functools import lru_cache
<<<<<<< HEAD
import threading
from functools import lru_cache
=======
from django.core.exceptions import FieldDoesNotExist, PermissionDenied, ValidationError
from django.core.files.storage import default_storage
from uuid6 import uuid7 as uuidv7  # noqa: F401
>>>>>>> origin/test-csu

logger = logging.getLogger(__file__)

cache = caches["default"]

_request_local = threading.local()


def get_current_user():
    return getattr(_request_local, "user", None)


def set_current_user(user):
    # called once per authenticated request and per async mutation task: a new
    # request scope, so the cache memo of the previous one must not leak into it
    clear_access_cache()
    _request_local.user = user


def clear_current_user():
    if hasattr(_request_local, "user"):
        del _request_local.user
    clear_access_cache()


def get_cache_memo():
    """Stands in for a cache that cannot be trusted across requests (core.cache_control)."""
    memo = getattr(_request_local, "cache_memo", None)
    if memo is None:
        memo = {}
        _request_local.cache_memo = memo
    return memo


def clear_access_cache():
    if hasattr(_request_local, "cache_memo"):
        del _request_local.cache_memo

__all__ = [
    "TimeUtils",
    "full_class_name",
    "comparable",
    "filter_validity",
    "prefix_filterset",
    "assert_string_length",
    "PATIENT_CATEGORY_MASK_MALE",
    "PATIENT_CATEGORY_MASK_FEMALE",
    "PATIENT_CATEGORY_MASK_ADULT",
    "PATIENT_CATEGORY_MASK_MINOR",
    "patient_category_mask",
    "ExtendedConnection",
    "get_scheduler_method_ref",
    "ExtendedRelayConnection",
    "CachedManager",
    "CachedModelMixin",
    "GenerateUUIDv7",
    "RandomUUID",
    "clean_fk",
    "clear_cache",
    "get_cache_key",
    "get_cached_foreign_key",
    "uuidv7",
]


class TimeUtils(object):

    @classmethod
    def now(cls):
        return core.datetime.datetime.now()

    @classmethod
    def date(cls):
        return core.datetime.datetime.date(cls.now())


def full_class_name(o):
    module = o.__class__.__module__
    if module is None or module == str.__class__.__module__:
        return o.__class__.__name__
    return module + '.' + o.__class__.__name__


def comparable(cls):
    """ Class decorator providing generic comparison functionality """

    def __eq__(self, other):
        return isinstance(other, self.__class__) and self.__dict__ == other.__dict__

    def __ne__(self, other):
        return not self.__eq__(other)

    cls.__eq__ = __eq__
    cls.__ne__ = __ne__
    return cls


def filter_validity(arg="validity", prefix='', **kwargs):
    validity = kwargs.get(arg)
    if validity is None:
        return [
            Q(**{f'{prefix}validity_to__isnull':True})
        ]
    return [
        Q(**{f'{prefix}validity_from__lte':validity}),
        Q(**{f'{prefix}validity_to__isnull':True}) | Q(**{f'{prefix}validity_to__gte':validity})
    ]


def filter_validity_business_model(arg='dateValidFrom__Gte', arg2='dateValidTo__Lte', **kwargs):
    date_valid_from = kwargs.get(arg)
    date_valid_to = kwargs.get(arg2)
    # default scenario
    if not date_valid_from and not date_valid_to:
        today = core.datetime.datetime.now()
        return __place_the_filters(date_start=today, date_end=None)

    # scenario - only date valid to set
    if not date_valid_from and date_valid_to:
        today = core.datetime.datetime.now()
        oldest = min([today, date_valid_to])
        return __place_the_filters(date_start=oldest, date_end=date_valid_to)

    # scenario - only date valid from
    if date_valid_from and not date_valid_to:
        return __place_the_filters(date_start=date_valid_from, date_end=None)

    # scenario - both filters set
    if date_valid_from and date_valid_to:
        return __place_the_filters(date_start=date_valid_from, date_end=date_valid_to)


def __place_the_filters(date_start, date_end):
    """funtion related to 'filter_validity_business_model'
    function so as to set up the chosen filters
    to filter the validity of the entity
    """
    if not date_end:
        return (
            Q(date_valid_from__isnull=False),
            Q(date_valid_to__isnull=True) | Q(date_valid_to__gte=date_start)
        )
    return (
        Q(date_valid_from__lte=date_end),
        Q(date_valid_to__isnull=True) | Q(date_valid_to__gte=date_start)
    )


def append_validity_filter(**kwargs):
    default_filter = kwargs.get('applyDefaultValidityFilter', False)
    date_valid_from = kwargs.get('dateValidFrom__Gte', None)
    date_valid_to = kwargs.get('dateValidTo__Lte', None)
    filters = []
    # check if we can use default filter validity
    if date_valid_from is None and date_valid_to is None:
        if default_filter:
            filters = [*filter_validity_business_model(**kwargs)]
        else:
            filters = []
    else:
        filters = [*filter_validity_business_model(**kwargs)]
    return filters


def flatten_dict(d, parent_key='', sep='_'):
    items = []
    for k, v in d.items():
        new_key = parent_key + sep + k if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))
    return dict(items)


def filter_is_deleted(arg='is_deleted', **kwargs):
    is_deleted = kwargs.get(arg)
    if is_deleted is None:
        is_deleted = False
    return (
        Q(is_deleted=is_deleted)
    )


def prefix_filterset(prefix, filterset):
    if type(filterset) is dict:
        return {(prefix + k): v for k, v in filterset.items()}
    elif type(filterset) is list:
        return [(prefix + x) for x in filterset]
    else:
        return filterset


def assert_string_length(str_value, length):
    if length and len(str_value) > length:
        raise Exception(
            _("core.string.over_max_length") % {
                'value': str_value, 'max_length': length})


PATIENT_CATEGORY_MASK_MALE = 1
PATIENT_CATEGORY_MASK_FEMALE = 2
PATIENT_CATEGORY_MASK_ADULT = 4
PATIENT_CATEGORY_MASK_MINOR = 8


def patient_category_mask(insuree, target_date):
    if type(target_date) is str:
        from core import datetime
        # TODO: this should be nicer
        target_date = datetime.date(*[int(x) for x in target_date.split("-")])
    mask = 0
    if not insuree.gender:
        raise NotImplementedError(_("core.insuree.unknown_gender"))
    if not insuree.dob:
        raise NotImplementedError(_("core.insuree.unknown_dob"))

    if insuree.gender.code in ('M', 'O'):
        mask = mask | PATIENT_CATEGORY_MASK_MALE
    else:
        mask = mask | PATIENT_CATEGORY_MASK_FEMALE

    if insuree.is_adult(target_date):
        mask = mask | PATIENT_CATEGORY_MASK_ADULT
    else:
        mask = mask | PATIENT_CATEGORY_MASK_MINOR
    return mask


def clear_cache(instance):
    cache.delete(get_cache_key(instance.__class__, instance.pk))


def get_cache_key(model, id):
    return f"cs_{model.__name__}_{str(id).lower()}"


class CachedManager(models.Manager):
    UNIQUE_FIELDS = {"pk", "id", "uuid"}
    CACHED_FK = {}

    def get(self, *args, **kwargs):
        """
        Overrides get() to use cache for single exact lookups on pk, id, or uuid.
        Returns a single instance or raises DoesNotExist/MultipleObjectsReturned.
        """
        if not getattr(self.model, "USE_CACHE", False):
            return super().get(*args, **kwargs)
        is_simple, key, value, field, lookup = self._is_simple_lookup(args, kwargs)

        if is_simple and lookup == "exact":
            # Try cache lookup for exact queries
            cache_result = self._handle_cache_lookup(field, value, lookup)
            if cache_result is not None:
                requested = str(self._normalize_value(value)).lower()
                for obj in list(cache_result):
                    # a stale or colliding entry must not return another object (dev-csu cache fix)
                    if str(self._normalize_value(getattr(obj, field, None))).lower() == requested:
                        logger.debug(
                            "Cache hit for get() with key: %s",
                            get_cache_key(self.model, self._normalize_value(value)),
                        )
                        return obj

        # Fallback to default get() for non-simple queries or cache miss
        instance = super().get(*args, **kwargs)

        # Cache the instance for future lookups
        instance.update_cache()
        return instance

    def _normalize_value(self, value):
        """Normalize value for cache key."""
        if isinstance(value, (str, uuid.UUID)):
            return str(value).lower()
        try:
            return int(value)
        except (ValueError, TypeError):
            return value

    def _is_simple_lookup(self, args, kwargs):
        """Check if query is a single exact or in lookup on unique fields."""
        if kwargs and len(kwargs) == 1:
            key = list(kwargs.keys())[0]
            field = key.split("__")[0] if "__" in key else key
            lookup = key.split("__")[-1] if "__" in key else "exact"
            return (
                field in self.UNIQUE_FIELDS and lookup in {"exact", "in"},
                key,
                kwargs.get(key),
                field,
                lookup,
            )
        elif args and len(args) == 1 and isinstance(args[0], Q):
            if len(args[0].children) == 1 and isinstance(args[0].children[0], tuple):
                field, value = args[0].children[0]
                lookup = field.split("__")[-1] if "__" in field else "exact"
                field = field.split("__")[0]
                return (
                    field in self.UNIQUE_FIELDS and lookup in {"exact", "in"},
                    field,
                    value,
                    field,
                    lookup,
                )
            else:
                logger.debug("Complex Q object detected: %s", args[0].children)
        return False, None, None, None, None

    def _instances_to_queryset(self, instances, ordered=False):
        """Convert a list of model instances to a QuerySet without hitting the database."""
        if not instances:
            return self.get_queryset().none()
        qs = self.get_queryset().filter(pk__in=[instance.pk for instance in instances])
        if ordered:
            qs = qs.order_by("pk")
            qs._result_cache = sorted(instances, key=lambda instance: instance.pk)
        else:
            qs._result_cache = list(instances)
        return qs

    # In CachedManager, update _handle_cache_lookup for 'exact' (similar changes for 'in' below)
    def _handle_cache_lookup(self, field, value, lookup):
        """Handle cache lookup for exact or in queries."""
        if lookup == "exact":
            cache_key = get_cache_key(self.model, self._normalize_value(value))
            cached_data = cache.get(cache_key)
            if cached_data:
                if isinstance(cached_data, dict):
                    # Instantiate from dict to ensure proper __init__ and dirtyfields state
                    cached_instance = self.model(**cached_data)
                    cached_instance._state.adding = (
                        False  # Mark as not new (DB-loaded simulation)
                    )
                    if hasattr(cached_instance, "_state"):
                        cached_instance._state.db = (
                            "default"  # Optional: Set DB alias if needed
                        )

                    for fk in self.CACHED_FK:
                        get_cached_foreign_key(cached_instance, fk)
                    logger.debug("Cache hit for key: %s", cache_key)
                    return self._instances_to_queryset([cached_instance], True)
                elif isinstance(cached_data, (uuid.UUID, str, int)):
                    return self._handle_cache_lookup("pk", cached_data, lookup)
                else:
                    logger.error("Wrong type in cache for key: %s", cache_key)
                    return None
            return None

        if lookup == "in":
            if not isinstance(value, (list, tuple, set)):
                return None
            values = [self._normalize_value(v) for v in value]
            cache_keys = [get_cache_key(self.model, v) for v in values]
            cached_results = cache.get_many(cache_keys)
            cached_instances = []
            uncached_values = []

            for v, ck in zip(values, cache_keys):
                data = cached_results.get(ck)
                if data:
                    if isinstance(data, dict):
                        instance = self.model(**data)
                        instance._state.adding = False
                        if hasattr(instance, "_state"):
                            instance._state.db = "default"
                        for fk in self.CACHED_FK:
                            get_cached_foreign_key(instance, fk)
                        cached_instances.append(instance)
                        logger.debug("Cache hit for key: %s", ck)
                    elif isinstance(data, (uuid.UUID, str, int)):
                        cache_result = self._handle_cache_lookup(
                            "pk", data, "exact"
                        )  # Note: Use 'exact' for recursion
                        if cache_result:
                            cached_instances.extend(cache_result._result_cache)
                            logger.debug("Cache hit for key: %s", ck)
                        else:
                            uncached_values.append(v)
                    else:
                        logger.error("Wrong type in cache for key: %s", ck)
                        uncached_values.append(v)
                else:
                    uncached_values.append(v)

            qs = self.get_queryset().none()
            if cached_instances:
                qs = self._instances_to_queryset(cached_instances)
            return qs, uncached_values, field

        return None

    def filter(self, *args, **kwargs):
        """
        Overrides filter() to use cache for single exact or in lookups on pk, id, or uuid.
        Returns a QuerySet to support chaining without unnecessary DB queries.
        """
        if getattr(self.model, "USE_CACHE", False):
            is_simple, key, value, field, lookup = self._is_simple_lookup(args, kwargs)
        else:
            is_simple = False
        if not is_simple:
            return super().filter(*args, **kwargs)

        # Try cache lookup
        cache_result = self._handle_cache_lookup(field, value, lookup)
        if cache_result is None:
            # Fallback to default filter for invalid lookups or cache miss
            return super().filter(*args, **kwargs)

        if lookup == "exact":
            return cache_result

        # Handle in lookup
        cached_qs, uncached_values, field = cache_result
        if uncached_values:
            db_filter = {f"{field}__in": uncached_values}
            db_qs = super().filter(**db_filter)

            db_instances = list(db_qs)
            for instance in db_instances:
                instance.update_cache()
            # Combine cached and DB instances into a single QuerySet
            if cached_qs:
                all_instances = cached_qs._result_cache + db_instances
            else:
                all_instances = db_instances
            cached_qs = self._instances_to_queryset(all_instances, True)

        return cached_qs

    def get_from_cache(self, **kwargs):
        """
        Utility method to fetch instances from cache or DB using ORM-like syntax.
        Returns a QuerySet.
        """
        is_simple, key, value, field, lookup = self._is_simple_lookup((), kwargs)
        if not is_simple:
            return None

        cache_result = self._handle_cache_lookup(field, value, lookup)
        if cache_result is None:
            return None

        if lookup == "exact":
            cached_qs = cache_result
            if cached_qs is not None:
                return cached_qs
            return None

        cached_qs, uncached_values, field = cache_result
        if uncached_values:
            return None

        return cached_qs


def get_cached_foreign_key(instance, fk_field_name):
    """
    Retrieves a ForeignKey-related object from cache for a given model instance, without querying the database.
    Args:
        instance: The model instance (e.g., User instance).
        fk_field_name: The name of the ForeignKey field (e.g., 'i_user').
    Returns:
        The cached related object or None if not in cache or invalid.
    """

    logger.debug(
        "get_cached_foreign_key called: instance=%s, fk_field_name=%s",
        instance,
        fk_field_name,
    )
    # Get the model field
    try:
        field = instance._meta.get_field(fk_field_name)
    except FieldDoesNotExist:
        logger.error(
            "Field %s does not exist on model %s",
            fk_field_name,
            instance._meta.model_name,
        )
        return None

    # Verify it's a ForeignKey
    if not isinstance(field, ForeignKey):
        logger.error(
            "Field %s on model %s is not a ForeignKey",
            fk_field_name,
            instance._meta.model_name,
        )
        return None

    # Get the ForeignKey value (e.g., i_user_id)
    fk_value = getattr(
        instance, field.attname
    )  # attname is the column name (e.g., i_user_id)
    if fk_value is None:
        logger.debug("ForeignKey value for %s is None", fk_field_name)
        return None

    related_model = field.related_model
    cached_data = cache.get(get_cache_key(related_model, fk_value))
    if not isinstance(cached_data, dict):
        logger.debug("No cached %s for %s", related_model.__name__, fk_value)
        return None
    related = related_model(**cached_data)
    related._state.adding = False
    related._state.db = "default"
    # fill the relation cache so that instance.<fk_field_name> does not hit the DB
    field.set_cached_value(instance, related)
    return related


def clean_fk(instance):
    """
    Returns a dictionary representation of a Django model instance
    with ForeignKey fields as _id and excluding relational fields.

    Args:
        instance: A Django model instance.

    Returns:
        dict: A dictionary containing field values suitable for model instantiation.
    """
    field_values = {}
    for field in instance._meta.get_fields():
        if not isinstance(
            field,
            (
                models.ForeignKey,
                models.ManyToOneRel,
                models.ManyToManyRel,
                models.ManyToManyField,
            ),
        ):
            field_values[field.name] = getattr(instance, field.name)
        elif getattr(instance, f"{field.name}_id", None) is not None:
            field_values[f"{field.name}_id"] = getattr(instance, f"{field.name}_id")
    return field_values


class GenerateUUIDv7(Func):
    """
    Cross-database UUIDv7 generator.

    Usage:
        from yourapp.db_functions import GenerateUUIDv7

        class YourModel(models.Model):
            id = models.UUIDField(
                primary_key=True,
                db_default=GenerateUUIDv7(),
                editable=False,
            )
    """
    output_field = UUIDField()
    template = '%(function)s()'

    def as_sql(self, compiler, connection, **extra_context):
        vendor = connection.vendor

        if vendor == 'postgresql':
            # PostgreSQL 18+ has native uuidv7()
            # Older versions use our custom uuid_generate_v7()
            pg_version = getattr(connection, 'pg_version', 0)
            if pg_version >= 180000:
                function = 'uuidv7'
            else:
                function = 'uuid_generate_v7'

        elif vendor == 'microsoft':
            # SQL Server - uses our custom function
            # Change to 'dbo.uuid_v8mssql' if you want the optimized version
            # for better clustered index performance
            function = 'dbo.uuid_v7'

        else:
            # Fallback for other databases (or raise error)
            function = 'uuid_generate_v7'

        extra_context['function'] = function
        return super().as_sql(compiler, connection, **extra_context)


class RandomUUID(Func):
    """Cross-database random UUID for Django 4.2"""
    function = None  # Will be overridden per backend
    output_field = UUIDField()
    arity = 0

    def as_postgresql(self, compiler, connection, **extra_context):
        # PostgreSQL 13+ has gen_random_uuid() built-in
        return self.as_sql(compiler, connection, function='gen_random_uuid', **extra_context)

    def as_microsoft(self, compiler, connection, **extra_context):  # MSSQL
        return self.as_sql(compiler, connection, function='NEWID', **extra_context)

    # Optional: fallback for other DBs (e.g. SQLite for dev)
    def as_sql(self, compiler, connection, **extra_context):
        if extra_context.get('function', self.function) is None:
            # You can raise or use a default
            raise NotImplementedError(f"RandomUUID not supported on {connection.vendor}")
        return super().as_sql(compiler, connection, **extra_context)


class CachedModelMixin:
    USE_CACHE = settings.CACHE_OBJECT_DEFAULT
    UNIQUE_FIELDS = {"id", "uuid", "pk"}

    @classmethod
    def bulk_update_cache(cls, objs):
        """
        Efficiently update caches for a list of updated objects after bulk_update.
        Call this manually after your manager's bulk_update if needed,
        or integrate into the manager method.
        """
        if not cls.USE_CACHE or not objs:
            return

        now = settings.CACHE_OBJECT_TTL  # or None for no timeout

        # Get unique fields once
        unique_fields = getattr(cls, "UNIQUE_FIELDS")

        # Primary caches: key(pk) -> full cleaned object
        primary_data = {}
        for obj in objs:
            if obj.pk:
                primary_data[get_cache_key(cls, obj.pk)] = clean_fk(obj)

        if primary_data:
            cache.set_many(primary_data, timeout=now)

        # Secondary caches: key(field_value) -> pk  (only if value != pk)
        secondary_data = {}
        for obj in objs:
            if not obj.pk:
                continue
            for f in unique_fields:
                try:
                    val = getattr(obj, f)
                except AttributeError:
                    continue  # skip if field doesn't exist (e.g. property)
                if val != obj.pk:  # your original condition
                    key = get_cache_key(cls, val)
                    secondary_data[key] = obj.pk

        if secondary_data:
            cache.set_many(secondary_data, timeout=now)

        logger.debug("Bulk cached %d instances of %s", len(objs), cls.__name__)

    def update_cache(self):
        """
        Updates the cache for this object after saving.
        """
        if self.USE_CACHE:
            cache.set(
                get_cache_key(self.__class__, self.pk),
                clean_fk(self),
                timeout=settings.CACHE_OBJECT_TTL,
            )
            unique_fields = getattr(
                self, "UNIQUE_FIELDS", {"id", "uuid", "pk"}
            )
            for f in unique_fields:
                # get_field raised an error on property raise
                if self.pk != getattr(self, f, self.pk):
                    cache.set(
                        get_cache_key(self.__class__, getattr(self, f)),
                        self.pk,
                        timeout=settings.CACHE_OBJECT_TTL,
                    )
            logger.debug("Saved and cached instance: %s", self)

    def delete_cache(self):
        """
        Deletes the cache entry for this object.
        """
        if self.USE_CACHE:
            cache_keys = [get_cache_key(self.__class__, self.pk)]
            for f in getattr(self, "UNIQUE_FIELDS", {"id", "uuid", "pk"}):
                value = getattr(self, f, self.pk)
                if value is not None and value != self.pk:
                    cache_keys.append(get_cache_key(self.__class__, value))
            cache.delete_many(cache_keys)
            logger.debug("Removed instance from cache: %s", cache_keys)

    class Meta:
        abstract = True


class ExtendedConnection(graphene.Connection):
    """
    Adds total_count and edge_count to Graphene connections. To use, simply add to the
    Graphene object definition Meta:
    `connection_class = ExtendedConnection`
    """

    class Meta:
        abstract = True

    total_count = graphene.Int()
    edge_count = graphene.Int()

    def resolve_total_count(self, info, **kwargs):
        if not info.context.user.is_authenticated:
            raise PermissionDenied(_("unauthorized"))
        return self.length

    def resolve_edge_count(self, info, **kwargs):
        if not info.context.user.is_authenticated:
            raise PermissionDenied(_("unauthorized"))
        return len(self.edges)


def get_scheduler_method_ref(name):
    """
    Use to retrieve the method reference from a str name. This is necessary when the module cannot be imported from
    that location.
    :param name: claim.module.submodule.method or similar name
    :return: reference to the method
    """
    split_name = name.split(".")
    module = __import__(".".join(split_name[:-1]))
    for subitem in split_name[1:]:
        module = getattr(module, subitem)
    return module


class ExtendedRelayConnection(graphene.relay.Connection):
    """
    Adds total_count and edge_count to Graphene Relay connections.
    """

    class Meta:
        abstract = True

    total_count = graphene.Int()
    edge_count = graphene.Int()

    def resolve_total_count(self, info, **kwargs):
        return len(self.iterable)

    def resolve_edge_count(self, info, **kwargs):
        return len(self.edges)


def get_first_or_default_language():
    from core.models import Language
    sorted_languages = Language.objects.filter(sort_order__isnull=False)
    if sorted_languages.exists():
        return sorted_languages.order_by('sort_order').first()
    else:
        return Language.objects.first()


def insert_role_right_for_system(system_role, right_id, migration_apps=None):
    # `migration_apps`: the historical apps a migration passes (openIMIS core signature)
    registry = migration_apps or apps
    RoleRight = registry.get_model("core", "RoleRight")
    Role = registry.get_model("core", "Role")
    existing_role = Role.objects.filter(is_system=system_role, validity_to__isnull=True).first()
    if not existing_role:
        logger.warning("Migration requested a role_right for system role %s but couldn't find that role", system_role)
    else:
        role_right = RoleRight.objects.filter(role=existing_role, right_id=right_id).first()
        if not role_right:
            role_right = RoleRight.objects.create(role=existing_role, right_id=right_id)

        return role_right


def remove_role_right_for_system(system_role, right_id, migration_apps=None):
    # `migration_apps`: the historical apps a migration passes (openIMIS core signature)
    registry = migration_apps or apps
    RoleRight = registry.get_model("core", "RoleRight")
    Role = registry.get_model("core", "Role")
    existing_role = Role.objects.filter(is_system=system_role, validity_to__isnull=True).first()
    if not existing_role:
        logger.warning("Migration requested to remove a role_right for system role %s but couldn't find that role",
                       system_role)
    role_right = RoleRight.objects.filter(role=existing_role, right_id=right_id).first()
    if role_right:
        role_right.delete()
        logger.info("Role right removed for system role %s and right ID %s", system_role, right_id)
    else:
        logger.warning("Role right not found for system role %s and right ID %s", system_role, right_id)


def convert_to_python_value(string):
    try:
        value = ast.literal_eval(string)
        return value
    except (SyntaxError, ValueError):
        return string


def is_valid_uuid(string):
    try:
        uuid_obj = uuid.UUID(str(string))
        return True
    except ValueError:
        return False


def validate_json_schema(schema):
    try:
        if not isinstance(schema, dict):
            schema = json.loads(schema)
        jsonschema.Draft7Validator.check_schema(schema)
        return []
    except jsonschema.exceptions.SchemaError as schema_error:
        return [{"message": _("core.utils.schema_validation.invalid_schema" % {
            'error': str(schema_error)
        })}]
    except ValueError as json_error:
        return [{"message": _("core.utils.schema_validation.invalid_json" % {
            'error': str(json_error)
        })}]


class DefaultStorageFileHandler:
    def __init__(self, file_path):
        self.file_path = file_path

    def save_file(self, file):
        self.check_file_path()
        default_storage.save(self.file_path, file)
        file.seek(0)

    def remove_file(self):
        if default_storage.exists(self.file_path):
            default_storage.delete(self.file_path)

    def get_file_content(self):
        if not default_storage.exists(self.file_path):
            raise FileNotFoundError("File does not exist at the specified path.")
        with default_storage.open(self.file_path, 'rb') as source:
            return source.read()

    def get_file_response_csv(self, file_name=None):
        if not default_storage.exists(self.file_path):
            raise FileNotFoundError("File does not exist at the specified path.")
        response = FileResponse(default_storage.open(self.file_path, 'rb'))
        response['Content-Type'] = 'text/csv'
        response['Content-Disposition'] = f'attachment; filename="{file_name if file_name else "default.csv"}"'
        return response

    def check_file_path(self):
        if default_storage.exists(self.file_path):
            raise FileExistsError("File already exists at the specified path.")

    @staticmethod
    def list_files(directory):
        """
        Get a list of files in the specified directory within default storage.
        """
        return default_storage.listdir(directory)


class ConfigUtilMixin:
    @classmethod
    def _load_config_fields(cls, default_cfg: Dict[str, Any]):
        """
        Load all config fields that match current AppConfig class fields, all custom fields have to be loaded separately
        """
        for field in default_cfg:
            if hasattr(cls, field):
                setattr(cls, field, default_cfg[field])

    @classmethod
    def _load_config_function(cls, function_name, path):
        """
        Load a function specified as module path into config.
        Example:
        "core.apps.function" will be loaded as "from core.apps import function" and assigned as "cls.function_name"
        """
        try:
            mod, name = path.rsplit(".", 1)
            if not mod or not name:
                raise ImportError("Invalid function path, module and function name are required")
            module = import_module(mod)
            function = getattr(module, name)
            setattr(cls, function_name, function)
        except ImportError as e:
            logger.error(f'Failed to configure function "%s" as "%s.%s": %s',
                         path, cls.__name__, function_name, str(e))


@lru_cache(maxsize=1)
def collect_all_gql_permissions():
    """
    Collect all GQL permission codes from Django app configs into a dict structure:
    {app: {perm_name: [perm_ids]}}.
    Scans for attributes in DEFAULT_CFG or DEFAULT_CONFIG ending with '_perms' that are lists.
    """
    excluded_apps = [
        "health_check.cache",
        "health_check",
        "health_check.db",
        "test_without_migrations",
        "rules",
        "graphene_django",
        "rest_framework",
        "health_check.storage",
        "channels",
        "graphql_jwt.refresh_token.apps.RefreshTokenConfig",
    ]
    all_apps = [
        app
        for app in settings.INSTALLED_APPS
        if not app.startswith("django") and app not in excluded_apps
    ]

    permissions_dict = {}
    for app in all_apps:
        try:
            app_module = __import__(f"{app}.apps")
            config_dict = None
            if hasattr(app_module.apps, "DEFAULT_CFG"):
                config_dict = flatten_dict(app_module.apps.DEFAULT_CFG)
            elif hasattr(app_module.apps, "DEFAULT_CONFIG"):
                config_dict = flatten_dict(app_module.apps.DEFAULT_CONFIG)

            if config_dict:
                app_perms = {}
                for key, value in config_dict.items():
                    if key.endswith("_perms") and isinstance(value, list):
                        app_perms[key] = [str(perm) for perm in value]
                if app_perms:  # Only add apps with permissions
                    permissions_dict[app] = app_perms
        except (ImportError, AttributeError):
            continue

    return permissions_dict


@lru_cache(maxsize=1)
def to_list_permissions():
    """Convert collected permissions to a set of all permission IDs."""
    permissions_dict = collect_all_gql_permissions()
    all_perms = set()
    for app_perms in permissions_dict.values():
        for perm_ids in app_perms.values():
            for perm_id in perm_ids:
                all_perms.add(int(perm_id))
    return sorted(list(all_perms))


def to_json_safe_value(value):
    """`value` if JSON can serialise it, else its string (ported from openIMIS core)."""
    try:
        json.dumps(value)
        return value
    except (TypeError, ValueError):
        return str(value)
