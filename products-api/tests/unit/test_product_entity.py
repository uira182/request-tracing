import pytest

from app.domain.entities.product import Product


@pytest.mark.unit
class TestProductFromDict:
    def test_populates_all_fields(self, sample_product_dict):
        product = Product.from_dict(sample_product_dict)

        assert product.id == "prod-1"
        assert product.tenant_id == "tenant-a"
        assert product.name == "Produto A1"
        assert product.description == "Descricao de Produto A1"
        assert product.file_url == "http://files.local/tenant-a/Produto A1.txt"
        assert product.allowed_roles == ["admin"]

    def test_converts_id_to_string(self, sample_product_dict):
        product = Product.from_dict(sample_product_dict)
        assert isinstance(product.id, str)

    def test_description_defaults_to_empty_string(self, sample_product_dict):
        sample_product_dict.pop("description")
        product = Product.from_dict(sample_product_dict)
        assert product.description == ""

    def test_file_url_defaults_to_empty_string(self, sample_product_dict):
        sample_product_dict.pop("file_url")
        product = Product.from_dict(sample_product_dict)
        assert product.file_url == ""

    def test_allowed_roles_defaults_to_empty_list(self, sample_product_dict):
        sample_product_dict.pop("allowed_roles")
        product = Product.from_dict(sample_product_dict)
        assert product.allowed_roles == []

    def test_multiple_allowed_roles(self, sample_product_dict):
        sample_product_dict["allowed_roles"] = ["admin", "viewer"]
        product = Product.from_dict(sample_product_dict)
        assert len(product.allowed_roles) == 2
        assert "viewer" in product.allowed_roles


@pytest.mark.unit
class TestProductInit:
    def test_direct_instantiation(self):
        product = Product(
            id="p-001",
            tenant_id="tenant-b",
            name="Doc X",
            description="Some doc",
            file_url="http://files.local/x.txt",
            allowed_roles=["admin"],
        )
        assert product.id == "p-001"
        assert product.name == "Doc X"
