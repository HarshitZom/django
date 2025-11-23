from datetime import datetime

from asgiref.sync import async_to_sync

from django.test import TestCase

from .models import ManyToManyModel, RelatedModel, SimpleModel


class AsyncRelatedManagerTest(TestCase):
    """
    Test async methods (acreate, aget_or_create, aupdate_or_create) on
    related managers (reverse ForeignKey and ManyToMany).
    """

    @classmethod
    def setUpTestData(cls):
        cls.s1 = SimpleModel.objects.create(
            field=1,
            created=datetime(2022, 1, 1, 0, 0, 0),
        )
        cls.s2 = SimpleModel.objects.create(
            field=2,
            created=datetime(2022, 1, 1, 0, 0, 1),
        )

    # Tests for reverse ForeignKey manager (ReverseManyToOneDescriptor)
    async def test_reverse_fk_acreate(self):
        """Test acreate on reverse ForeignKey manager."""
        related = await self.s1.relatedmodels.acreate()
        self.assertIsInstance(related, RelatedModel)
        self.assertEqual(related.simple, self.s1)
        self.assertEqual(await self.s1.relatedmodels.acount(), 1)

    async def test_reverse_fk_aget_or_create_creates(self):
        """Test aget_or_create on reverse ForeignKey manager when object doesn't exist."""
        # First, create a related object
        existing = await self.s1.relatedmodels.acreate()

        # Try to get_or_create with different criteria
        related, created = await self.s1.relatedmodels.aget_or_create(id=999)
        self.assertIsInstance(related, RelatedModel)
        self.assertEqual(related.simple, self.s1)
        self.assertIs(created, True)
        self.assertEqual(await self.s1.relatedmodels.acount(), 2)

    async def test_reverse_fk_aget_or_create_gets(self):
        """Test aget_or_create on reverse ForeignKey manager when object exists."""
        # Create a related object
        existing = await self.s1.relatedmodels.acreate()

        # Get it
        related, created = await self.s1.relatedmodels.aget_or_create(id=existing.id)
        self.assertEqual(related.id, existing.id)
        self.assertEqual(related.simple, self.s1)
        self.assertIs(created, False)
        self.assertEqual(await self.s1.relatedmodels.acount(), 1)

    async def test_reverse_fk_aupdate_or_create_creates(self):
        """Test aupdate_or_create on reverse ForeignKey manager when creating."""
        related, created = await self.s1.relatedmodels.aupdate_or_create(
            name="test_name"
        )
        self.assertIsInstance(related, RelatedModel)
        self.assertEqual(related.simple, self.s1)
        self.assertEqual(related.name, "test_name")
        self.assertIs(created, True)
        self.assertEqual(await self.s1.relatedmodels.acount(), 1)

    async def test_reverse_fk_aupdate_or_create_updates(self):
        """Test aupdate_or_create on reverse ForeignKey manager when updating."""
        # Create a related object with the s1 foreign key
        existing = await RelatedModel.objects.acreate(simple=self.s1, name="old_name")

        # Update it using the name field
        related, created = await self.s1.relatedmodels.aupdate_or_create(
            id=existing.id,
            defaults={"name": "new_name"},
        )
        self.assertEqual(related.id, existing.id)
        self.assertEqual(related.simple, self.s1)
        self.assertEqual(related.name, "new_name")
        self.assertIs(created, False)
        self.assertEqual(await self.s1.relatedmodels.acount(), 1)

    # Tests for ManyToMany manager (ManyToManyDescriptor)
    @async_to_sync
    async def test_m2m_acreate(self):
        """Test acreate on ManyToMany manager."""
        m2m = await ManyToManyModel.objects.acreate()
        simple = await m2m.simples.acreate(field=10)
        self.assertIsInstance(simple, SimpleModel)
        self.assertEqual(simple.field, 10)
        self.assertEqual(await m2m.simples.acount(), 1)
        # Verify the relationship
        self.assertIn(simple, [s async for s in m2m.simples.all()])

    @async_to_sync
    async def test_m2m_acreate_with_through_defaults(self):
        """Test acreate on ManyToMany manager with through_defaults."""
        m2m = await ManyToManyModel.objects.acreate()
        simple = await m2m.simples.acreate(field=20, through_defaults=None)
        self.assertIsInstance(simple, SimpleModel)
        self.assertEqual(simple.field, 20)
        self.assertEqual(await m2m.simples.acount(), 1)

    @async_to_sync
    async def test_m2m_aget_or_create_creates(self):
        """Test aget_or_create on ManyToMany manager when object doesn't exist."""
        m2m = await ManyToManyModel.objects.acreate()
        simple, created = await m2m.simples.aget_or_create(field=30)
        self.assertIsInstance(simple, SimpleModel)
        self.assertEqual(simple.field, 30)
        self.assertIs(created, True)
        self.assertEqual(await m2m.simples.acount(), 1)
        # Verify the relationship
        self.assertIn(simple, [s async for s in m2m.simples.all()])

    @async_to_sync
    async def test_m2m_aget_or_create_gets(self):
        """Test aget_or_create on ManyToMany manager when object exists."""
        from asgiref.sync import sync_to_async

        m2m = await ManyToManyModel.objects.acreate()
        # Add an existing SimpleModel to the relationship
        await sync_to_async(m2m.simples.add)(self.s1)

        # Try to get_or_create with the same field value
        simple, created = await m2m.simples.aget_or_create(field=1)
        self.assertEqual(simple.id, self.s1.id)
        self.assertEqual(simple.field, 1)
        self.assertIs(created, False)
        self.assertEqual(await m2m.simples.acount(), 1)

    @async_to_sync
    async def test_m2m_aget_or_create_new_with_unique_field(self):
        """
        Test aget_or_create on ManyToMany manager creates a new object
        when no matching object exists.
        """
        m2m = await ManyToManyModel.objects.acreate()

        # Get or create with unique field value that doesn't exist
        simple, created = await m2m.simples.aget_or_create(field=999)
        self.assertEqual(simple.field, 999)
        self.assertIs(created, True)
        # The newly created object is added to the relationship
        self.assertEqual(await m2m.simples.acount(), 1)

    @async_to_sync
    async def test_m2m_aupdate_or_create_creates(self):
        """Test aupdate_or_create on ManyToMany manager when creating."""
        m2m = await ManyToManyModel.objects.acreate()
        simple, created = await m2m.simples.aupdate_or_create(
            field=40, defaults={"field": 41}
        )
        self.assertIsInstance(simple, SimpleModel)
        # When creating, defaults are merged with kwargs, so field=40 wins
        # (field is in the lookup kwargs, which take precedence)
        self.assertEqual(simple.field, 41)  # defaults override when creating
        self.assertIs(created, True)
        self.assertEqual(await m2m.simples.acount(), 1)
        # Verify the relationship
        self.assertIn(simple, [s async for s in m2m.simples.all()])

    @async_to_sync
    async def test_m2m_aupdate_or_create_updates(self):
        """Test aupdate_or_create on ManyToMany manager when updating."""
        from asgiref.sync import sync_to_async

        m2m = await ManyToManyModel.objects.acreate()
        # Add s1 to the relationship
        await sync_to_async(m2m.simples.add)(self.s1)

        # Update it
        simple, created = await m2m.simples.aupdate_or_create(
            id=self.s1.id,
            defaults={"field": 100},
        )
        self.assertEqual(simple.id, self.s1.id)
        self.assertEqual(simple.field, 100)
        self.assertIs(created, False)
        self.assertEqual(await m2m.simples.acount(), 1)

    @async_to_sync
    async def test_m2m_aupdate_or_create_new_unique(self):
        """
        Test aupdate_or_create on ManyToMany manager creates new object
        when no match is found.
        """
        m2m = await ManyToManyModel.objects.acreate()

        # Update or create with a unique field that doesn't exist
        simple, created = await m2m.simples.aupdate_or_create(
            field=888,  # This doesn't exist
            defaults={"field": 889},
        )
        self.assertEqual(simple.field, 889)  # defaults apply on create
        self.assertIs(created, True)
        # The newly created object is added to the relationship
        self.assertEqual(await m2m.simples.acount(), 1)

    @async_to_sync
    async def test_m2m_with_through_defaults(self):
        """Test ManyToMany async methods with through_defaults parameter."""
        m2m = await ManyToManyModel.objects.acreate()

        # Test aget_or_create with through_defaults
        simple1, created1 = await m2m.simples.aget_or_create(
            field=50, through_defaults=None
        )
        self.assertIs(created1, True)
        self.assertEqual(await m2m.simples.acount(), 1)

        # Test aupdate_or_create with through_defaults
        simple2, created2 = await m2m.simples.aupdate_or_create(
            field=60, through_defaults=None
        )
        self.assertIs(created2, True)
        self.assertEqual(await m2m.simples.acount(), 2)
