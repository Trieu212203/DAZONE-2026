"""Định dạng số kiểu Việt Nam và tên use case, dùng chung cho báo cáo và slide."""
SWAP = str.maketrans(",.", ".,")
USE = {  # diễn giải của nhóm từ mã report_sub_cat
    "Access_Service_Balance_Increase": "Nạp điện thoại", "Obligation_Payment_Utility_Service": "Tiện ích",
    "Access_Service_Prepaid_Product": "Thẻ trả trước", "Goods_Transaction_Platform": "Sàn mua sắm",
    "Interactive_Service_Gameplay": "Game", "Unknown_Type": "Chưa phân loại",
    "Obligation_Payment_Education_Fee": "Học phí", "OnDemand_Service_Food_Delivery": "Giao đồ ăn",
    "Access_Service_Data_Access": "Gói data", "Obligation_Payment_Recurring_Service": "Dịch vụ định kỳ",
    "Obligation_Payment_Loan_Repayment": "Trả nợ vay"}


def n(x, d=0):
    return f"{x:,.{d}f}".translate(SWAP)


def p(x, d=1):
    return n(100 * x, d) + "%"


def sg(x):
    return ("+" if x > 0 else "−") + n(abs(100 * x), 1)
