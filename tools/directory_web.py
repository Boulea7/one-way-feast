"""Web-only directory, never a source of route coordinates.

The rows are the masked, name-classified CC BY 4.0 extract © 2026
BizLocationDB. City aliases translate existing labels for search. They do
not infer any missing locality from the coordinates. Menu counts credit
Drive Thru Index, 2026-12-06, and remain separate from the August extract.
"""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re

REGIONAL = Path(__file__).resolve().parents[1] / "sources/regional"

# A few romanizations are shared between provinces, e.g. Suzhou, Taizhou
# and Fuzhou. Keep province-only labels in Hubei, Hainan and Henan intact.
ALIASES = {
    "北京": {
        "Beijing": "北京",
    },
    "天津": {
        "Tianjin": "天津",
    },
    "河北": {
        "Baoding": "保定", "Cangzhou": "沧州", "Chengde": "承德", "Handan": "邯郸", "Hengshui": "衡水",
        "Langfang": "廊坊", "Qinhuangdao": "秦皇岛", "Shijiazhuang": "石家庄", "Tangshan": "唐山",
        "Xingtai": "邢台", "Zhang Jia Kou Shi": "张家口", "Zhangjiakou": "张家口",
    },
    "山西": {
        "Changzhi": "长治", "Datong": "大同", "Jincheng": "晋城", "Jinzhong": "晋中", "Linfen": "临汾",
        "Lv Liang Shi": "吕梁", "Shuozhou": "朔州", "Taiyuan": "太原", "Xinzhou": "忻州",
        "Yangquan": "阳泉", "Yuncheng": "运城",
    },
    "内蒙古": {
        "Baotou": "包头", "Bayannur": "巴彦淖尔", "Chifeng": "赤峰", "Hinggan League": "兴安盟",
        "Hohhot": "呼和浩特", "Hulunbuir": "呼伦贝尔", "Ordos City": "鄂尔多斯", "Tongliao": "通辽",
        "Ulanqab": "乌兰察布", "Wuhai": "乌海", "Xilingol League": "锡林郭勒盟",
    },
    "辽宁": {
        "Anshan": "鞍山", "Benxi": "本溪", "Chaoyang, Liaoning": "朝阳", "Dalian": "大连",
        "Dandong": "丹东", "Fushun": "抚顺", "Fuxin": "阜新", "Huludao": "葫芦岛", "Jinzhou": "锦州",
        "Liaoyang": "辽阳", "Panjin": "盘锦", "Shenyang": "沈阳", "Tieling": "铁岭", "Yingkou": "营口",
    },
    "吉林": {
        "Baicheng": "白城", "Baishan": "白山", "Changchun": "长春", "Jilin City": "吉林市",
        "Liaoyuan": "辽源", "Siping": "四平", "Songyuan": "松原", "Tonghua": "通化",
        "Yanbian Korean Autonomous Prefecture": "延边",
    },
    "黑龙江": {
        "Daqing": "大庆", "Harbin": "哈尔滨", "Jiamusi": "佳木斯", "Jixi": "鸡西", "Mudanjiang": "牡丹江",
        "Qiqihar": "齐齐哈尔", "Qitaihe": "七台河", "Shuangyashan": "双鸭山", "Suihua": "绥化",
    },
    "上海": {
        "Shanghai": "上海",
    },
    "江苏": {
        "Changzhou": "常州", "Huaian": "淮安", "Lianyungang": "连云港", "Nanjing": "南京",
        "Nantong": "南通", "Suqian": "宿迁", "Suzhou": "苏州", "Taizhou": "泰州", "Wuxi": "无锡",
        "Xuzhou": "徐州", "Yancheng": "盐城", "Yangzhou": "扬州", "Zhenjiang": "镇江",
    },
    "浙江": {
        "Hangzhou": "杭州", "Huzhou": "湖州", "Jiaxing": "嘉兴", "Jinhua": "金华", "Lishui": "丽水",
        "Ningbo": "宁波", "Quzhou": "衢州", "Shaoxing": "绍兴", "Taizhou": "台州", "Wenzhou": "温州",
        "Zhoushan": "舟山",
    },
    "安徽": {
        "Anqing": "安庆", "Bengbu": "蚌埠", "Bozhou": "亳州", "Chizhou": "池州", "Chuzhou": "滁州",
        "Fuyang": "阜阳", "Hefei": "合肥", "Huaibei": "淮北", "Huainan": "淮南",
        "Huangshan City": "黄山", "Lu'An": "六安", "Maanshan": "马鞍山", "Suzhou": "宿州",
        "Tongling": "铜陵", "Wuhu": "芜湖", "Xuancheng": "宣城",
    },
    "福建": {
        "Fuzhou": "福州", "Longyan": "龙岩", "Nanping": "南平", "Ningde": "宁德", "Putian": "莆田",
        "Quanzhou": "泉州", "Sanming": "三明", "Xiamen": "厦门", "Zhangzhou": "漳州",
    },
    "江西": {
        "Fuzhou": "抚州", "Ganzhou": "赣州", "Ji'An": "吉安", "Jingdezhen": "景德镇", "Jiujiang": "九江",
        "Nanchang": "南昌", "Pingxiang": "萍乡", "Shangrao": "上饶", "Xinyu": "新余", "Yichun": "宜春",
        "Yingtan": "鹰潭",
    },
    "山东": {
        "Binzhou": "滨州", "Dezhou": "德州", "Dongying": "东营", "Heze": "菏泽", "Jinan": "济南",
        "Jining": "济宁", "Liaocheng": "聊城", "Linyi": "临沂", "Qingdao": "青岛", "Rizhao": "日照",
        "Taian": "泰安", "Weifang": "潍坊", "Weihai": "威海", "Yantai": "烟台", "Zaozhuang": "枣庄",
        "Zibo": "淄博",
    },
    "河南": {
        "Anyang": "安阳", "Hebi": "鹤壁", "Henan": "河南", "Jiaozuo": "焦作", "Kaifeng": "开封",
        "Luohe": "漯河", "Luoyang": "洛阳", "Nanyang": "南阳", "Pingdingshan": "平顶山",
        "Puyang": "濮阳", "Sanmenxia": "三门峡", "Shangqiu": "商丘", "Xinxiang": "新乡",
        "Xinyang": "信阳", "Xuchang": "许昌", "Zhengzhou": "郑州", "Zhoukou": "周口",
        "Zhumadian": "驻马店",
    },
    "湖北": {
        "Enshi City": "恩施", "Ezhou": "鄂州", "Huanggang": "黄冈", "Huangshi": "黄石", "Hubei": "湖北",
        "Jingmen": "荆门", "Jingzhou": "荆州", "Shiyan": "十堰", "Suizhou": "随州", "Wuhan": "武汉",
        "Xiangyang": "襄阳", "Xianning": "咸宁", "Xiaogan": "孝感", "Yichang": "宜昌",
    },
    "湖南": {
        "Changde": "常德", "Changsha": "长沙", "Chenzhou": "郴州", "Hengyang": "衡阳",
        "Huaihua": "怀化", "Loudi": "娄底", "Shaoyang": "邵阳", "Xiangtan": "湘潭",
        "Xiangxi Tujia and Miao Autonomous Prefecture": "湘西", "Yiyang": "益阳",
        "Yongzhou": "永州", "Yueyang": "岳阳", "Zhangjiajie": "张家界", "Zhuzhou": "株洲",
    },
    "广东": {
        "Chaozhou": "潮州", "Dongguan": "东莞", "Foshan": "佛山", "Guangzhou": "广州", "Heyuan": "河源",
        "Huizhou": "惠州", "Jiangmen": "江门", "Jieyang": "揭阳", "Maoming": "茂名", "Meizhou": "梅州",
        "Qingyuan": "清远", "Shantou": "汕头", "Shanwei": "汕尾", "Shaoguan": "韶关",
        "Shenzhen": "深圳", "Yangjiang": "阳江", "Yunfu": "云浮", "Zhanjiang": "湛江",
        "Zhaoqing": "肇庆", "Zhongshan": "中山", "Zhuhai": "珠海",
    },
    "广西": {
        "Baise": "百色", "Beihai": "北海", "Chongzuo": "崇左", "Fangchenggang": "防城港",
        "Guigang": "贵港", "Guilin": "桂林", "Hezhou": "贺州", "Laibin": "来宾", "Liuzhou": "柳州",
        "Nanning": "南宁", "Qinzhou": "钦州", "Wuzhou": "梧州",
    },
    "海南": {
        "Danzhou": "儋州", "Haikou": "海口", "Hainan": "海南", "Sanya": "三亚",
    },
    "重庆": {
        "Chongqing": "重庆",
    },
    "四川": {
        "Bazhong": "巴中", "Chengdu": "成都", "Dazhou": "达州", "Deyang": "德阳",
        "Gan Zi Zang Zu Zi Zhi Zhou": "甘孜", "Guang'An": "广安", "Guangyuan": "广元",
        "Leshan": "乐山", "Liangshan Yi Autonomous Prefecture": "凉山", "Luzhou": "泸州",
        "Meishan": "眉山", "Mianyang": "绵阳", "Nanchong": "南充", "Neijiang": "内江",
        "Panzhihua": "攀枝花", "Suining": "遂宁", "Yaan": "雅安", "Yibin": "宜宾", "Zigong": "自贡",
        "Ziyang": "资阳",
    },
    "贵州": {
        "Anshun": "安顺", "Bijie": "毕节", "Guiyang": "贵阳", "Liupanshui": "六盘水",
        "Qiandongnan Miao and Dong Autonomous Prefecture": "黔东南",
        "Qiannan Buyei and Miao Autonomous Prefecture": "黔南",
        "Qianxinan Buyei and Miao Autonomous Prefecture": "黔西南", "Tongren": "铜仁",
        "Zunyi": "遵义",
    },
    "云南": {
        "Baoshan": "保山", "Dali": "大理", "Dehong Dai and Jingpo Autonomous Prefecture": "德宏",
        "Honghe Hani and Yi Autonomous Prefecture": "红河", "Kunming": "昆明", "Lijiang": "丽江",
        "Puer": "普洱", "Qujing": "曲靖", "Wenshan Zhuang and Miao Autonomous Prefecture": "文山",
        "Xishuangbanna Dai Autonomous Prefecture": "西双版纳", "Yuxi": "玉溪", "Zhaotong": "昭通",
    },
    "西藏": {
        "Lhasa": "拉萨",
    },
    "陕西": {
        "Ankang": "安康", "Baoji": "宝鸡", "Hanzhong": "汉中", "Shangluo": "商洛", "Weinan": "渭南",
        "Xi'An": "西安", "Xianyang": "咸阳", "Yan'An": "延安", "Yulin": "榆林",
    },
    "甘肃": {
        "Dingxi": "定西", "Jiayuguan City": "嘉峪关", "Jiuquan": "酒泉", "Lanzhou": "兰州",
        "Pingliang": "平凉", "Qingyang": "庆阳", "Tianshui": "天水", "Zhangye": "张掖",
    },
    "青海": {
        "Haidong": "海东", "Xining": "西宁",
    },
    "宁夏": {
        "Wuzhong": "吴忠", "Yinchuan": "银川",
    },
    "新疆": {
        "Changji Hui Autonomous Prefecture": "昌吉", "Wu Lu Mu Qi Shi": "乌鲁木齐",
    },
}


def directory():
    summary = json.loads((REGIONAL / "summary.json").read_text(encoding="utf-8"))
    source = REGIONAL / "cn-kfc.csv"
    if hashlib.sha256(source.read_bytes()).hexdigest() != summary["derived_sha256"][source.name]:
        raise ValueError("The masked KFC directory changed. Review the new extract.")
    with source.open(encoding="utf-8", newline="") as stream:
        entries = list(csv.DictReader(stream))
    places, comparisons = [], []
    for row in entries:
        region = row["region_zh"]
        city = row["city"]
        if not all(re.fullmatch(r"\d+\.\d{2}", row[k]) for k in ("lat", "lon")):
            raise ValueError("Only two-decimal directory coordinates may be displayed")
        places.append([row["id"], region, city, ALIASES[region][city],
                       row["name"].strip(), row["decision"], row["reason"],
                       int(row["lat"].replace(".", "")), int(row["lon"].replace(".", ""))])
    counts = Counter(p[1] for p in places)
    cells = Counter(tuple(p[-2:]) for p in places)
    expected = summary["cn_kfc"]
    if (len({p[0] for p in places}) != len(places) or len(places) != expected["rows"]
            or len(cells) != expected["coordinate_pairs"]
            or sum(n for n in cells.values() if n > 1) != expected["shared_cell_rows"]
            or Counter(p[5] for p in places) != expected["decisions"]
            or Counter(p[6] for p in places) != expected["reasons"]):
        raise ValueError("Directory totals do not match the verified summary")
    with (REGIONAL / "dti.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            region, url = row["region_zh"], row["region_url"]
            if (row["price_date"] != "2026-12-06" or int(row["directory_ids"]) != counts[region]
                    or not re.fullmatch(r"https://drivethruindex\.com/brands/kfc-cn/[a-z-]+", url)):
                raise ValueError("Unrecognized comparison for " + region)
            comparisons.append([region, int(row["menu_count"]), url])
    if (len(comparisons) != len(counts) or {v[0] for v in comparisons} != set(counts)
            or sum(v[1] for v in comparisons) != 14228):
        raise ValueError("The independent price listing totals changed")
    # No coordinates are copied in either direction. Keep an explicit ID pair.
    with (REGIONAL / "citations.csv").open(encoding="utf-8", newline="") as stream:
        citations = {r["code"]: r["station_id"] for r in csv.DictReader(stream)}
    if (len(citations) != 621 or len(set(citations.values())) != len(citations)
            or not citations.keys() <= {p[0] for p in places}):
        raise ValueError("Check the KFC citation ledger")
    return {"places": places, "comparisons": comparisons, "citations": citations}


if __name__ == "__main__":
    table = directory()
    print(len(table["places"]), "masked directory rows,", len(table["comparisons"]), "regions")
