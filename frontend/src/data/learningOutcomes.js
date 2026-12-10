export const learningOutcomes = [
  {
    image: 'request',
    topics: '应用层 / DNS / HTTP',
    title: '读懂一次网页访问',
    description: '从域名解析开始，沿浏览器请求追到服务端响应。学会辨认 DNS 查询、HTTP 请求方法、响应状态码和首部字段。',
    action: '进入应用层',
    to: '/chapters/ch2',
  },
  {
    image: 'transport-v2',
    topics: '运输层 / TCP / UDP',
    title: '解释数据为什么能可靠到达',
    description: '对照 TCP 与 UDP 的行为，用序号、确认、超时重传和拥塞控制，解释丢包时发生了什么，以及应用为什么选择不同的传输方式。',
    action: '进入运输层',
    to: '/chapters/ch3',
  },
  {
    image: 'routing',
    topics: '网络层 / IP / CIDR',
    title: '追踪数据包走过的路径',
    description: '用 CIDR 判断地址归属，在转发表中按最长前缀匹配选择下一跳，理解数据包如何穿过一个个网络。',
    action: '进入网络层',
    to: '/chapters/ch4',
  },
  {
    image: 'link-layer-v2',
    topics: '链路层 / 以太网 / MAC / ARP',
    title: '看懂一帧如何抵达下一跳',
    description: '在抓包里观察 ARP 请求与应答，理解设备如何查找下一跳的 MAC 地址，以及交换机怎样学习地址、转发以太网帧。',
    action: '进入链路层',
    to: '/chapters/ch6',
  },
]
