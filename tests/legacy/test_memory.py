
from src.core.memory_map import MemoryMap, CellStatus

warehouse = MemoryMap()

# Nhập 5 sản phẩm SKU_A vào kệ (2, 3)
warehouse.commit_fill((2, 3), "SKU_A", 5)

# Kiểm tra vị trí chứa SKU_A
print(warehouse.find_sku("SKU_A"))

# Lấy 2 sản phẩm
warehouse.commit_pick((2, 3), 2)

cell = warehouse.get_cell((2, 3))
print(cell.quantity)

# Lấy tiếp 3 sản phẩm
warehouse.commit_pick((2, 3), 3)

cell = warehouse.get_cell((2, 3))
print(cell.status)
print(cell.sku_label)
