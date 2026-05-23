import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "http://127.0.0.1:8765"


class TestProductListUI:
    """商品列表页面 UI 测试"""

    @pytest.mark.ui
    def test_product_table_has_rows(self, logged_in_admin):
        """商品列表页表格有数据行"""
        browser = logged_in_admin
        browser.get(f"{BASE_URL}/products")
        rows = browser.find_elements(By.CSS_SELECTOR, "#product-table tbody tr")
        assert len(rows) >= 7

    @pytest.mark.ui
    def test_search_functionality(self, logged_in_admin):
        """搜索功能：输入 iPhone 后仅显示匹配商品"""
        browser = logged_in_admin
        browser.get(f"{BASE_URL}/products")
        browser.find_element(By.ID, "search-input").send_keys("iPhone")
        browser.find_element(By.ID, "search-btn").click()
        WebDriverWait(browser, 5).until(
            lambda d: len(d.find_elements(By.CSS_SELECTOR, "#product-table tbody tr")) < 7
        )
        rows = browser.find_elements(By.CSS_SELECTOR, "#product-table tbody tr")
        assert len(rows) >= 1
        assert "iPhone" in browser.page_source


class TestProductCreateUI:
    """商品创建 UI 流程测试"""

    @pytest.mark.ui
    @pytest.mark.smoke
    def test_create_product_flow(self, logged_in_admin):
        """完整创建商品流程：打开弹窗 → 填表单 → 保存 → 表格出现新商品"""
        browser = logged_in_admin
        browser.get(f"{BASE_URL}/products")

        # 点击新增按钮
        browser.find_element(By.ID, "add-btn").click()
        modal = WebDriverWait(browser, 3).until(
            EC.visibility_of_element_located((By.ID, "product-modal"))
        )
        assert "active" in modal.get_attribute("class")

        # 填写表单
        browser.find_element(By.ID, "prod-name").send_keys("Selenium 创建的商品")
        browser.find_element(By.ID, "prod-price").send_keys("199.99")
        browser.find_element(By.ID, "prod-stock").clear()
        browser.find_element(By.ID, "prod-stock").send_keys("88")
        browser.find_element(By.ID, "prod-desc").send_keys("UI 自动化测试创建")

        # 选分类
        from selenium.webdriver.support.ui import Select
        Select(browser.find_element(By.ID, "prod-category")).select_by_visible_text("图书")

        # 保存
        browser.find_element(By.ID, "save-btn").click()

        # 等待页面刷新并验证新商品出现
        WebDriverWait(browser, 5).until(
            lambda d: "Selenium 创建的商品" in d.page_source
        )
        assert "Selenium 创建的商品" in browser.page_source

    @pytest.mark.ui
    def test_cancel_button_closes_modal(self, logged_in_admin):
        """取消按钮关闭弹窗"""
        browser = logged_in_admin
        browser.get(f"{BASE_URL}/products")
        browser.find_element(By.ID, "add-btn").click()
        WebDriverWait(browser, 3).until(
            EC.visibility_of_element_located((By.ID, "product-modal"))
        )
        browser.find_element(By.ID, "cancel-btn").click()
        WebDriverWait(browser, 3).until(
            lambda d: "active" not in d.find_element(By.ID, "product-modal").get_attribute("class")
        )


class TestProductEditUI:
    """商品编辑 UI 流程测试"""

    @pytest.mark.ui
    def test_edit_product_flow(self, logged_in_admin):
        """编辑商品：点击编辑按钮 → 修改价格 → 保存 → 验证更新"""
        browser = logged_in_admin
        browser.get(f"{BASE_URL}/products")

        # 点击第一个商品（ID=1, iPhone 15 Pro）的编辑按钮
        edit_btn = browser.find_element(By.CSS_SELECTOR, "tr[data-id='1'] .edit-btn")
        edit_btn.click()

        # 等待弹窗并验证预填数据
        WebDriverWait(browser, 3).until(
            EC.visibility_of_element_located((By.ID, "product-modal"))
        )

        # 修改价格
        price_input = browser.find_element(By.ID, "prod-price")
        price_input.clear()
        price_input.send_keys("8888.00")

        browser.find_element(By.ID, "save-btn").click()

        # 刷新后验证价格已更新
        browser.get(f"{BASE_URL}/products")
        WebDriverWait(browser, 5).until(
            lambda d: "8888.00" in d.page_source
        )


class TestProductDeleteUI:
    """商品删除 UI 流程测试"""

    @pytest.mark.ui
    def test_delete_product_flow(self, logged_in_admin):
        """删除商品：点击删除 → 确认弹窗 → 商品从表格消失"""
        browser = logged_in_admin
        browser.get(f"{BASE_URL}/products")

        # 找最后一个商品的删除按钮（保证 ID 固定可定位）
        delete_btn = browser.find_element(By.CSS_SELECTOR, "tr[data-id='7'] .delete-btn")
        product_name = delete_btn.get_attribute("data-name")
        assert product_name == "已下架商品"

        # 确保 alert 弹窗可以被处理
        delete_btn.click()
        alert = browser.switch_to.alert
        assert "已下架商品" in alert.text
        alert.accept()

        # 等待页面刷新，确认商品 7 已消失
        WebDriverWait(browser, 5).until(
            lambda d: len(d.find_elements(By.CSS_SELECTOR, "tr[data-id='7']")) == 0
        )
