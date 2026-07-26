
def transform_location(chinese_city):
    # 中文到英文的城市名映射表
    city_dict = {
        '北京': 'Beijing',
        '上海': 'Shanghai',
        '广州': 'Guangzhou',
        '深圳': 'Shenzhen',
        '成都': 'Chengdu',
        '杭州': 'Hangzhou',
        '青岛': 'Qingdao',
        '重庆': 'Chongqing',
        '天津': 'Tianjin',
        '武汉': 'Wuhan',
        '西安': 'Xian',
        '南京': 'Nanjing',
        '长沙': 'Changsha',
        '厦门': 'Xiamen',
        '大连': 'Dalian',
        '三亚': 'Sanya',
        '昆明': 'Kunming',
        '桂林': 'Guilin',
        '苏州': 'Suzhou',
        '哈尔滨': 'Harbin',
        '沈阳': 'Shenyang',
        '郑州': 'Zhengzhou',
        '济南': 'Jinan',
        '福州': 'Fuzhou',
        '合肥': 'Hefei',
        '南昌': 'Nanchang',
        '贵阳': 'Guiyang',
        '海口': 'Haikou',
        '兰州': 'Lanzhou',
        '拉萨': 'Lhasa',
        '呼和浩特': 'Hohhot',
        '乌鲁木齐': 'Urumqi',
        '银川': 'Yinchuan',
        '西宁': 'Xining',
        '太原': 'Taiyuan',
        '石家庄': 'Shijiazhuang',
        '长春': 'Changchun',
        '南宁': 'Nanning',
        '珠海': 'Zhuhai',
        '无锡': 'Wuxi',
        '宁波': 'Ningbo',
        '巴塞尔': 'Basel',
        '苏黎世': 'Zurich',
        '伦敦': 'London',
        '巴黎': 'Paris',
        '纽约': 'New York',
        '东京': 'Tokyo',
        '首尔': 'Seoul',
        '曼谷': 'Bangkok',
    }

    if not chinese_city:
        return None

    if all('\u4e00' <= char <= '\u9fff' for char in chinese_city):
        exact = city_dict.get(chinese_city)
        if exact:
            return exact
        for cn, en in sorted(city_dict.items(), key=lambda x: -len(x[0])):
            if cn in chinese_city:
                return en
        return None
    else:
        return chinese_city
