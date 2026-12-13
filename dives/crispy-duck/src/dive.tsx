// TUTORIAL: a MotherDuck "Dive" is a dashboard written as a React component.
// React describes the screen as a function of data: when the data changes, React
// redraws. The HTML-like code is called JSX, and { } inside it runs JavaScript.
//
// Reading order: imports, constants (colours, table names), small display pieces,
// then CrispyDuck() at the bottom half, which holds the state, the SQL queries and
// the six "chapters" of the story.

// useSQLQuery runs SQL, useExport downloads results, useDiveState remembers choices.
// d3 does maths for colours and maps; recharts draws charts.
import { useDiveState, useExport, useSQLQuery } from '@motherduck/react-sql-query';
import { useEffect, useRef, useState } from 'react';
import * as d3 from 'd3';
import { Bar, BarChart, Cell, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

// The share this dashboard reads, and the name the SQL uses for it.
export const REQUIRED_DATABASES = [
	{ type: 'database', path: 'md:crispy_duck_public', alias: 'crispy_duck_gold' },
];

// Greyskull palette
// Colours, named once so they are easy to change.
const C = {
	purple: '#5f00c5', red: '#ff3621', yellow: '#f2c811', green: '#117865', blue: '#2272b4', mint: '#2ff3d0',
	ink: '#120d1f', panel: 'rgba(95,0,197,0.14)', line: 'rgba(95,0,197,0.55)', text: '#f4f1fb', muted: '#a79fc0', md: '#0777b3',
};
// Anton (SIL Open Font License 1.1), subset to capitals, digits and punctuation, embedded because Dives cannot load web fonts.
const FONT_CSS = "@font-face{font-family:'CrispyHead';font-style:normal;font-weight:400;font-display:swap;src:url(data:font/woff2;base64,d09GMgABAAAAABr4ABEAAAAANdAAABqcAAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAGhwbIBwqBmAAgQ4IgT4JnAwRCAq/SLcbATYCJAOBdAt+AAQgBYNKByAMgWEb+S8VbNxFdjtQSLG/MaKoEWtTD/D/hwRuDEH7sF4CBUHJiI1HDAbn1wzaFo+SM42rsSP8CVHEcBwsnpp1tzudqf69+PUBSsrH6msn26YRAeXhE9FLgigRFbRDA8qhGiHJ7A+0zX8gnBgTo1HEgSAHYhRtYAboqWhjRKyycVFl1N/8M4p1as/bTGcefNpdSas73jsDgkwkU2UrJMsBGapcGVSwK1PnaK6cWUouxBs4ChzgE28ByKFTX2fKurJE6mDX/rZiJE5hPAIhDNojyUCCbd1yA0Jxf3HFkM4cP+raAsrg+Vf3ysPUsgpPfZ2SIxco4JI+tZywXlHOdzLMGWZv05XDP9Pl8+D0AU2/TD7N3+dKQkUlspxsSW/9Yj6abU5ITc2UqZykgBOR7lQ5oF+2LxDYgdvbecKf12mu/yu+q++KsB3SMBZw67ABDuP3E+T/L8UnK/SlOCAHraDsguOUbMc95O3G0oRgq+C4cQFhAhpp6twuc6cOc9exw174//5I9Z77389qAQphJkrrTrHsngkGY5kaF2jZrFSueXXI0KFFrHY/0BB2jK16PNlI1GWiGP2oJQAHAH0MS+JBgDCwh6wN+l+eLmyhwgW8IuRAAgMATE7iKDDzDnGEv2MGxe/qUrCExDA9QetQK3AA0X09BrBpneLjwbmZo7ngDAAteFmln7pquIb2lL2CfwagJ+5d3CcCsf8MAqBhYTzWYqaZznMbAX6SUU+6pd+W7OxQStZB47c9bvLapDdYAI6rNf8AFqJzh6LhofDE5cSGKzsszgQkOMREHDDwebPHRuXF0VRMbmw1hlu1zivNWsB6DJd+IOF9HEuAON4Pn8E5YtzyHDFW7JEp2IREwLYnEVHrQj7tN5n77w8MeHRF0HvXOjru28+m0ZixmbaxC3V4vct5Z+snCywVeJNGJvL1Epyrr4ibX4n9daZP+Ui6N48Qb6500eXLVA+c98AH4JYOe0C5lWMAwbAcBQjUqw9QSHtCF27MxAEhJedYyMIglrZ5C8KdY8Gy8UIGTQu7PO5Jo8EcGY3u+R5/7yzO3rwnX5/GPkxhPUiB5+nQ+iQRpoj5aBAzDdKHEhXo9TpphX/PYflXP002R9MRYi95qNvW79Tgd9175fklzNRrcbw1dPxkUorbtExP9RPCkbZ8C43+jZEj6a7rFhkso3zYz40t6RAdimxGrwJxLE6Blwl4dGYeo+6U+qn9k+bSkylUjUsun83axsAw0wLZayShRgtwyEhg3rSCxo2EZhE92s77tu4SECYnA4VXtH4UAFDZcCrAmkCU6cJ7niAonX/D31OU7VgLy5spb7hmy5KaN0HdJDCcbVRxHi+ggR6XeyCuRvrYnkUVYK3RQPpH4ECg9abTg0hcwuH0kslnAcxRxcAa83B6KgN9b15ujeKSDx5k5gaTYVGqjaHALZhnGXV1ldbgFhROGWW4jjKagDrLGLLZHJtEjKYTQ8EZOaBUpRN7VujeRvJOvS15zXBRSGOPr1w34GFSEcflFyKRjWfR8D7BL7HnBny8smEqyiWTL11d8Zml+6jrLVrUQICvO6mw4dAeY4/0OBDi62b6ut0Rc37WhYtHKBBwlwZZFlgjfphaHvFY3Bv2MsAlFagvXkxowmCnu1bWrtfz2qptGw4GkUiUHwOGy8lNYqSSx2GTcePTFoDQhiCBy19M6f6BxZgpQPZ2EoFFGeFYxDZEiZIvspVZ8OWaxBitEFP0M7CWaHLBt1h/ZIEEBeKwUZoblZlImio3U2Gu0kKVNfWta+DedgH1wYuI8nUnqVTg24hp3Y9LgGISn42rYhdfzzbEDG7oegbr2bVT7nRkxJAxSo3SoLQoHcoEZYoyQ5mjpzWkDlptiP2ZrMhAIX3g1gQW1nFrbsGgMR+aXmAHIhPxaEKbFU3uk4fizgJoV7kkijO+F3VB7PQKT4uj9NQ01fdMVARc9z7klfTtB5gpm9jj64AhT+G+BCT/0GTdfqcrZT/F+t4lh5BaJjoI4Jb9jgJHqG7VgWNwF+S0JfMEhUjiUl0OUI+Ygc/d9YF5r5F04DLv87DYHydcvL4UOAWQfKd3jHmQQSsXS25icvmwW5tI3R1/TuOsSSqafQiLGI7wMa9kqqt0wnRx6DIvL+YWs+2gQelqLKHjbBvlkOU54yl7phKMuVU4m/bJYmwcnPmSF89uVDqmyDpuVpxicAzxVOa0yywz18K0yrNDbO5NzAvowLIgkjOaqdn0Rvz6LHBuDyaVZp6L0HqlfMhFIwYMHQswBk9GL/tlhRRrE3SN16mSWr3Trp0Cd4eNcGSDz8cviiMLRrzqMW5hv/6VNFG6jOeDnLxqa24WCsoFS5JYOWXacFuWpLaqbFO0zDj1jfNvuY1N38SfNNbtvgVOg+nY2+AsuuELcbab3TG4D8GKbZd+R22IUSNbXzRYj6I+PK+qUkulKzz8d1GMlse2mzys/xWTSAa9IJfdvNYV52Om2Zus6F4HnIZl2H2EvM1eK2iUYwb8wIiHvtXDKKfXauHD3hl5OPAIBRCIcTTcx+AkRU+eDJI9lUrGXV0tZj1FUMfA+cnWp6MXd69qDCezAiw3seG4Z6dT5FaA5659nAi4pQQphVUQpRTXBJKklFZBlprkfLnjojOprIDKTWo47rvpFLUqoO2mHdm47W73rl4V9FPTQekUhimNqmCcukxQ5HPidPrJGuWOGepkbvjuhDZaFGfAlVhm0iqj9UaGMpsYtjGz3Saa9oDCoQ+kY0anjSxNzrFcYrnGcusX3TN6ZMZPKR6vON5xfOL49ot+GQ2/znj6hl/z6Pb3iPWeNZp7Sb3zZnEZfQTd2TjeYb8QpAQHnJwEF5qKVKnZGxggDALtYM3/kQAG1QDwoJCCELBmacYeVu88161HKb3ylH86gJzh/BfJ2lz2llyXvbUtVaEpvarJw0Gkn0jLsalz2Rdvh1cts3iqM+b3ZocrjRYPVFtWty3rubpZvW2+ZNHooCbszIH7eXMmPLA80YQN7dxHHsgoJijo+jjOSmv0eZQAFBG9SKnRUvRe599AtrzCI1pZEaz4BUNNQuEztGCSdiqECCoWsclikCVRfAYtKqhc1m/7Mp0L6XSZ7yyRmr5MSopNQHNy6NTxKZ6WnshiZu95naExfIAhA4w8MthR7dLV/VlmwT2tzLwLSzkrKwFkycPFBKSzdNPJwpAnSKwq7GAqe55VNAd0vUUsX73bF31NpiYq/fyPLdVcGSbSxV+YCaaA4utBO9sTDCRRyPwKbZ5xHAPUxBIVufsBw3dlp8b+SyJrkQfI9hHULwGBzFEHbjyvocn9jHwN9w5XU/iTBqq3at3T1iLTj/IpzgLBLOpK2hmy607UIbPewOWkNkrtrGyjcN5pvxDbTxLwnXjqXq/39//xJk0+N9c73V3KbuINyu7orHcavXDbLEN5ZUdWtpZoaRFD42h9aLR7Tiieclm14rLBhV1a2pORcnVbLIwLtSaLOA4WG4i2rdDs+k74BTCOPDfVtsUVwAl7LbFOm936K3aS1HCZkbjCAwtqBh9GadGPgsZYxCZsEk0GWGQipjT70u1h9nC2gblCiU/yDfqCIbGy+4ggT6wDlbg3PcqqWGDlOEU6x7OKdXexSdoMFhmfYtO0ozPy1gNaDU8toa/QOYlIYZH7oiizjzcjcBWPbZYNRxOsdxpE8zjDKvidRvYzSZT0Ro0ZUCW6qdYkFeIzdrEC5IvGYVtLNFNY1JZcyZ0LDTArcInf+H9gahNkd/96/clzTNL2ONAMCPxCZAySZhYlQzYb/aRgeX1Hk8iwkBguGbTJFhmNwG3wEXjScEu2SlZWlBJsnz8Si6sNo9ZgTJUqD2b+pXbIi4S20ZRGeGgfJ5DuS7YozLIw4u5BulVN6Ijz1x3eWKEzjnUeKJrgwwTE5dv2Bw+y+kBOZYSjldBSzmj9WR7D+5s2ztGyBiMtKV1mFJ7HDkLndENuFGQG/7927EJvZDO2Mdmi1jamf/thn8n9lc0keWiIKyXcU60ID8N7bFo4qz+cmyD1+xfrP0G+qnnbw4UH5LGWGyllZxa7pBGia1FX+yBRRehhRydGqEiSFal52Sbi8MJGr1zteMj/dYz8vMZLkpm2BBsOYbE6g67JkxMjwiNWVyQ6f/RFJKZZRsRHUNnnyA0239+eaL28LNjoNrZFQI1wlTBjXRXBDMyLz8BCf6e5HMMtFa1O2X0R10ur2VeTtp6k7qOypMrk8Q1adZLrbqZUnppzXrmHF8yOzoR0eDakHZeUPLpeykGtrry++1qWfjzTYORCib6WXO7QkZoB6VOFXLvNNSx1Alx1PFxtA/y/6O/5Ip6S8+WL7F6hLj08nNFzwPS0yssZH8mdL/59DBjuf9ndHcVwwEekylNZzOaUWVHY3OQ4VpAT3nvavurQzND3+3ZI3mybuWr5+a+mWZySohy0OIbF8Zxx0eLsH/cnfZ9fxY+8eN3ZGd/USPyzzOZ16eM2TG1SLNObT8XcPewSBD50UpQXyZ+MzfyFjbz+tStCDufQ4gz9Z+VvSlFHjgbRgfFaEbo9b5L70v09+aN+jxxR9ksYATyXYN9Yu+KorEC/rWtP7Osdant959MDnHZuA2M+HS11cGAp9j+4cV81Q3Ko6ccZy8IxIC5rj8PHteevyX6U3P/02wfgOgm/uTox7o5sN1Is93cCpHU+1EozPkxZNxRNMj2m7XEsejulfZ9ezyCGmCYiHokhxNHE8PyV+sjgPuLsaKIsmkXR69yrky3GkpUxyqRVWe/m3pzS4xXHmXSZ0ZqtqZnx/kerNJqzVUan+Vp5KIsDBjys9uQvDHCeabrnwt+B7fx21WI/9yp2nvRSjkqxeQOWnbVDnn5w1tL8y/mJ6R+Fa0pjF/VVKSPbj5+TM9PKZslg9oG1VY5zE91WER4ZSbU9pD3HrVXFtpmxfwMt8PiM5FGO07tLVXeNqo2Ks0pvW1G6Zqrt2JGqu8bFxtWfn+j4aTrTVVC+Te2R+/rFnOy/wsdXZr0l45XdJ1ZYMNT8x6sX109VGiVnVMZlz13g/2LmCo93LUtLQtIiopizhmdEOfuz/TmXzzzOZA5uu85yWVieIlXqFG0zpQ6doK5T82hp3gukQa42LVWiKVWM8D0EWRuai6qGx/8jzlWv/F5PR2vtVV8cppevvWi283mHtxLdlIlm06XvqbStW8/nJG9Yl5FEbjhae8hM/faWyo/zPxPdSHfLyrQw6ceOlu69f2u94eqGn8Y/OimEmnk+exWcGJpsUxXv1auuwfGRZ5+miw5jDmku3tvm1RA6KeQ5M1MP8JnZXl7MbP4BYqdDxuadMWiSpzcrKWbn5k1anc2D+EHcNA1e49z8gqDC5RJUOLv/0VyU+9PyIdxrQ0rXO+sm1nEE9AhxMkc3PhHNWSk7EBz288d2zEVcvy4lZje1t3k77V/G6QsZkRSwMExMu84x9qYx0yy8xG11bh53cxVXFFfzBPJtiOiPhqChKu8KsG0CeZ7iquIK8s0quxpRs7HySjyDS0oMRUVOvpLMpdmCkJVbq0UTx04okHsrj5x73Cz/dbn/LNUi8/L1TB2tkdSWZ7MwqUV+3LIVTcysP+maJZQVpZrNymc2ymf7ikjVLIJFsWYTgVIm3X+KFaP7sM9oX/Bn4BHCFg++VXCDR76S4kcBZIjtfHErMrq6afKAY/gbxSN64frStCR+eHTy8VT6RdvjuQjnJ31JRejhEc5rN0w40EQcXZO3xv7ORIB9z4QD+cKj0atFD6733r59o/dB0VXkT/ECkYWh4yJ7mUg4NUA4jmLxsx0BX8Ek+SOai1rFdKBSlPqd29amWXxp3Gl3drS0WlXGex1c7kfLFHNqdeW8VaX/HsCNh62Ppid8UR8tJ49tPn4o8Taai4aQunKymzLCm0jXPgbyZTXuorJux4pAj8sO49Vt5ZPxXAHu18HDC8t9Nma++RhUf60wsJc/s8lqFc/Q2M6QfPZJs/z3JS/wXX47bEPVoQLOKsuy+SGrtjSdk7mIx7rrv63J1mrfRLHVmQmrEZOXnV9/nCs4HzQ1QyK1z6/jpojnJ+nBc3FKekz62gQ+M0HmWayHM/w0NPTyRteswANp9mH04DKzvbWkftv5UvnsmLbprUGKgPjmE1FPZkoZmBDb2luJsClXokkPFp17/unr6OZozewrUWne/vmLWdGDEbyf5IFPP19b/xgnvX4zRvpx6PXHnwMytlMoTyW1VorF8apSFY8XWk1Zoflm3D5aaOAYBqHJBwA3n3AVcsQXQE6IiG3ri7JxXF1luuyjuYwhcBP/CFVMESdoNOM0EPtvqdsE7B3kdVHLNPRhAP29qawdV8cQdRVfcFO336DKGch7z8EM7wOB+3hBbJcyDTy7TgF7cE8sq8dVw06AyAiZCXCzrIKMtNe5oOW1oSY6B4kC5MM+dd1HLh4qVG0jtNLJ6XQmp1ojgz4mI08tyubxR98Hr97/GRDGcZfjSCcF1AMyv4wGlR0EuAWf69U9i0kq7ybSEZrsUVjU3b29gI7HOCpGstoLmnxQKbGrKotcJpHblBzMeqGcTZjS5kId77hwUR2pOfTEAlFi2hQotFWzBk5BFaUsqDogjPeqs8r1mioHxxCHzo6OgXRVAccsSzMVkZGkFpTh0OehpJcPBH3yTgmT4fC2ZWV9HNBUiQ7lOlNFjVr0wCm3rUZJhRt4Ti3rzc3GuDRjJrvZ71n55cBZ76+ngIZNOD/lFAqK8iPMwkF9J1ZCt5HAObRXiHkf89YjEI5Z1DEdc7mlYSGDUThqxxxhdJspNsrIcbj7WjHUSnYyiWAJlsJ8pNlqj77br96qBpRr+h1QnPIb3HUG1XteCIV4d7sF3X0u6ouZqJDYXeUyjY3khuN4fGSN6QsBaphsZowNddxL/FZHStLz4YG7jBuWcGm/vvJU79aFCAhDFLDGhVK1MISJDLXc4bpEo53VaKVDJ09sSNyk8pyXkIZD3zIQ5NspY6g4CiI61RNChQ5V5ybHWfngwl5b5jJNtGw62JHk7cBiTFA2lo7dI8TXL3qbRcbqDM9QPnF2s5zPNM/BXtwbfS3rwb9kSfvTbIN6BMcAiTcaIAkAXwJooc1G5WLBXiy29JWFS0xymUg2fvY9fPVerZ0WS7SyUEIs4bc6S1BKCvIJqSISvkeMIt48vuhu7yGhjPJVmYPkCTBP7+MHMFGjayeI0cXJ7dP7B+c3q2lXjwdVGvtuSbiCVxrFvCVgjI30OURV3rgAebDoSzPAosXgiUYK1tjdFh2nYn3k2+jdWAq16db6CjE5Eezd42ff/Zz6JtVgugPQwN8gMBX7CLpzAjL7C/pLMabQe4RFrTJRDoCTcLKOynGcH2v/jaK4cPzsu/XqrRpG7gE1b9sPnusSxkxL95u2YU/rXnHkILmL4lB7/bVGnJi32247GhRN2bgNNnEzm3q/mXHfqILDoCh49x7m1Ji84krNMZLWilCL+hEh+BTu+WFm6ttVyuyfZqH7eeKUQ3gohzeNTSXfGjuxQZjgw9iMin3uYnWFgmIHvmYDvxh4rneTxWBQd0+EJ9GRPy7VHWR1GPoTuZPoULqsy9kMZvdCsaO7PdmzFQP94idKHmwQx6bNul0XMvStEhz7cb9qn9xtQVP7Z1y0n0So8qGXhXURVMR80EhVjaoXwP9XaQQ66HIL1TemsVvCnctDgGIlCFlcbpzd5laoVpZO+utl0fTtMQEEjhJ3OR/X3duohHRveyCEJxmYAcTriUv8TgaEwUKdQsQtIVwcD3jP+bzu3sYlrHXb99lsTOpmwCRbGQAGMJCOU8jVXCIiW8wfa1pFSXtHZ6aswQ5T4qwJRckRO1xuaosHGNpXQVw8OnP7MYM9MgUU/niGcD+86G7vQuFR/WMtjAj6fhjz0+vRMAy4AZf212ebs2k3XI1WeRYMwoFVrPU2iHFfPvA6b06Lif0Xp2YQurxR0ggn5hBJYUjyHtuxO/xXDgoWYHCYLyDRA3wO8nChcghxmhnjKL7Y3gZsD/1Jgz5spSR11PkGLW/kappAYkLdJKaN+B/OCMXGDQKlAPLjXpgjRKBje/l3PnCizDzfmkiWymOVl72bKcox4KSCcyjEVOY5RBapr1hJZxybVcktd0jN7aPfroz8kQw2w7G8ZLYhaG7ihui8cfaQgffEFlWdZh+fJaoiiQ6d1DLJQ+7uPzOqXNjmKyYdHnbyVYwNbEe5x5YYE7AmnrHGiUjxd/l7DubB2tLyLI4C9+iw7TSenvCitIK6AMgMIu0Hqdr0u0hL7of9sgsWRRxtX8Fq5HT97msEui8A4G2/9rnGK3fFP51MAgDA8/vvAgBA/xz5/679qzKPPiEABAQAADjAL6qlvYzwn0p45jalxPknKsOo6crnPOSbTyw8YldniC9MiWojzUVd7uKUJ7P2D/wHj0KZ85lX2p6f2jwo0zwgyHUWu1WRgfhBrmJohaAtNnq2ac4rvvVeQI3yTqtxvuB1C0l1896OSNK4Vzk4mThntZT2WumYvZdsOdf4wTEe1dDq4l2DYruPYz5wSSl2PedWZ8zqG/98EYTvRsqWy2AvWIR82RIvXgqjDe8QQeCMDEsBYL2jDwZRSxu+oAUk6ADgGMDXAkKB/xYI9OD/BQpn3FlgsOnbAoeHZfjmAmxWApky5RpUKpAnXzUaNy5Lm0aOYpXtp7TKyrIkTYzKHSussWwc+nENyxdysipMd6REjJUjtpCzb8tTAEW4ySw82aaX9LAyn56nmEoufVbdtb4zv4agngYelfXZ/XYclbCaX0hmquTGY67e9iI6bJU65voijI04nW/ce1o0loCALkYBRC51naZbW65MrVmZ6QW0oLBa3kPLw8fjjs29UQuai/33GHI9/hMenYP/cZgah1uWdAL3q4aqlatB8z+bCme9gC5g/klNX4N47XCCiOSMsAgUBNHtCEwmRuNliCeBg7cnfHs+tv9VMzABMlhggAYgwFQUbg+qhVL1PFCA22oGbkEsdsJ3AfYZ+io5xs+RoKbA7SSKmnUec4E0A5DAbcmWd0LzGnwNFMRIvARxJbDxtgTEAD2Hm3y9JCxV40mpJ4k5CNwOAA==) format('woff2');}";
const HEAD = "'CrispyHead', Impact, Haettenschweiler, 'Arial Narrow Bold', sans-serif";
const BODY = "'DM Sans', system-ui, -apple-system, 'Segoe UI', sans-serif";
const RATING_COLOURS = [C.red, C.red, C.red, C.yellow, C.blue, C.mint];

const REPO = 'https://github.com/GreyskullAnalytics/crispy_duck_or_crusty_duck';
const OGL = 'https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/';
const SOURCES: [string, string][] = [
	['FSA hygiene ratings', 'https://ratings.food.gov.uk/open-data'],
	['Overture Maps Places', 'https://docs.overturemaps.org/guides/places/'],
	['Source code', REPO],
];

// Database values can arrive as other types (or empty), so convert to a number before maths.
const N = (v: unknown): number => (v == null ? 0 : Number(v));
// Makes typed text safe to put inside SQL: doubles quotes, removes wildcard characters.
const esc = (s: string) => s.replace(/'/g, "''").replace(/[%_\\]/g, '');
// Full table names: "database"."schema"."table".
const T = '"crispy_duck_gold"."serving"."chinese_food_businesses"';
const CUISINE = '"crispy_duck_gold"."serving"."cuisine_ratings_by_area"';
const SNAP = '"crispy_duck_gold"."serving"."rating_snapshots"';

// The "how sure are we" filter: each choice allows a set of confidence levels.
const TIERS: Record<string, string[]> = {
	'All': ['high', 'medium', 'low', 'name_only'],
	'Matched on a map': ['high', 'medium', 'low'],
	'Confident': ['high', 'medium'],
	'Very confident': ['high'],
};
const TIER_HELP: Record<string, string> = {
	'All': 'Everything we found, including places where the only clue is a Chinese sounding name like Wok, Dragon or Peking. Biggest sample, least certain.',
	'Matched on a map': 'Places we matched to a Chinese restaurant listing on Overture Maps. Drops the name-only guesses.',
	'Confident': 'Matched to a Chinese listing and the names are very similar. A few may still be the wrong place next door.',
	'Very confident': 'Same name, within 60 metres of the map listing. Smallest sample, most certain.',
};
// Logo artwork as SVG drawing instructions. Nothing to learn here.
const SKULL = 'M191,506 C188,505 179,501 176,499 C175,498 169,493 163,487 C148,473 148,472 130,462 C113,451 111,450 107,447 C101,442 98,433 96,417 C94,387 90,370 83,360 C82,358 80,357 78,356 C74,355 70,351 68,346 C65,339 63,337 58,335 C53,333 50,330 47,326 C44,322 44,321 45,315 C45,309 47,303 51,294 C52,290 52,287 50,282 C49,280 48,276 47,273 C46,270 45,267 44,266 C43,262 40,250 39,246 C37,237 37,235 36,228 C35,223 35,215 34,209 L34,198 L30,198 C22,196 12,189 8,181 C6,177 6,176 6,170 C6,165 7,162 8,158 C13,145 26,132 45,122 C50,119 50,119 53,114 C64,88 81,65 102,48 C124,30 129,27 147,19 C154,16 160,14 176,10 C196,6 217,5 237,8 C244,9 250,10 252,10 C253,11 256,12 260,12 C278,16 292,23 313,41 C320,46 320,46 322,46 C332,44 350,48 366,56 C378,61 385,68 390,79 C396,91 400,103 400,117 C400,126 400,127 397,134 C394,142 388,155 385,158 C384,160 384,160 385,164 C385,167 386,175 387,186 C387,202 387,205 386,216 C386,222 384,234 384,241 C383,250 381,259 380,265 C377,278 377,281 382,293 C387,306 386,312 375,322 C366,331 363,335 363,336 C363,336 362,339 360,342 C358,345 356,348 354,350 C352,352 350,354 350,355 C349,356 349,360 348,363 C348,371 345,388 344,398 C343,402 342,409 342,414 C341,431 335,439 317,451 C315,453 311,455 309,457 C307,459 302,463 297,466 C284,475 279,480 277,482 C273,489 258,500 248,504 C242,506 241,506 236,506 C233,506 230,505 228,504 C226,504 224,503 217,504 C213,504 208,504 205,505 C199,506 195,506 191,506 L191,506 M211,496 C219,495 220,495 226,497 C234,498 237,498 247,496 C250,495 254,493 256,491 C263,487 268,482 272,478 C273,476 276,473 278,471 C280,470 285,466 289,463 C306,450 318,440 325,430 C333,420 334,417 335,408 C337,395 338,383 339,379 C340,374 340,371 341,362 C342,358 342,353 343,351 C344,350 345,348 345,348 C345,347 334,341 332,341 C331,341 330,343 326,357 C323,365 319,377 317,383 C316,389 312,399 310,406 C304,425 304,426 302,427 C301,428 297,428 293,429 C286,430 286,430 285,428 C284,427 282,394 283,393 C284,392 286,393 290,394 C294,396 297,396 297,396 C297,396 297,395 297,394 C297,394 294,392 290,391 C287,389 283,388 283,387 C282,386 281,357 282,356 C283,356 285,355 286,355 C288,355 291,355 293,355 C295,355 296,354 297,352 C298,349 304,341 307,338 C309,337 312,335 314,334 C321,330 331,332 343,338 C345,339 348,340 349,340 C351,340 352,338 353,334 C354,333 355,331 356,331 C356,330 357,329 357,329 C357,328 358,327 358,325 C361,319 366,304 368,296 C371,285 370,281 365,270 L361,261 L361,246 C361,227 361,228 348,217 C344,214 340,210 338,208 C335,204 332,198 330,192 C330,187 330,167 330,165 C332,161 336,162 337,166 L338,167 L340,166 C343,163 359,147 362,143 L364,139 L362,132 C358,117 346,91 334,73 C327,62 305,42 291,33 C274,23 267,20 243,16 C222,13 202,13 185,16 C178,18 160,22 156,23 C135,30 119,42 96,65 C79,82 72,93 65,111 C62,120 56,141 56,148 L55,152 L57,152 C59,151 75,144 81,140 C94,133 111,122 119,116 C128,108 127,110 161,78 C163,76 167,72 170,69 C173,66 176,63 176,62 C176,62 174,59 172,56 C168,51 167,50 168,47 C168,46 168,43 168,42 C168,39 168,39 201,39 C229,39 232,39 234,40 C239,42 239,42 237,55 C236,61 235,69 235,72 C234,76 233,85 232,93 C230,101 229,107 229,108 C228,109 226,109 225,109 C223,109 222,108 218,104 C216,101 213,97 212,96 C210,94 209,93 209,93 C208,93 205,96 202,99 C198,103 194,106 193,107 C192,107 191,109 190,110 C186,113 169,127 148,143 C121,164 116,168 107,173 C102,176 98,179 97,179 C96,180 95,181 94,181 L91,182 L91,190 C91,202 89,212 85,219 C83,222 78,227 69,235 C63,240 62,244 64,260 C66,268 66,269 64,275 C64,279 62,283 62,284 C60,287 60,307 63,316 C64,320 67,327 68,330 C73,338 81,348 83,349 C85,350 86,350 90,347 C92,345 96,343 99,342 C106,339 114,338 120,341 C128,344 133,350 138,363 C139,366 140,367 141,367 C141,367 145,366 149,366 C156,365 157,365 158,366 C159,368 159,369 160,391 C162,410 162,408 159,409 C158,410 154,410 152,410 C148,410 148,410 148,411 C148,413 150,414 155,414 C160,413 161,414 162,414 C162,415 162,420 163,426 C163,431 164,436 164,437 C165,439 163,440 156,441 C152,441 149,441 148,441 C148,441 137,420 124,395 C103,353 102,349 100,350 C98,350 90,355 90,356 C90,357 91,358 92,360 C97,371 100,382 103,410 C105,425 105,425 107,429 C114,438 127,451 135,456 C149,465 155,469 163,478 C168,482 173,487 174,488 C178,493 191,497 200,498 C202,498 207,497 211,496 L211,496 M170,438 C169,437 169,435 169,434 C169,432 168,429 168,426 C167,417 167,414 168,413 C168,412 170,411 172,411 C174,411 177,410 179,409 L183,408 L184,410 C185,410 185,413 185,415 C185,418 186,424 186,428 C187,435 187,437 186,438 C185,438 182,439 178,439 C171,440 170,440 170,438 M192,438 C191,437 191,431 190,423 C190,411 190,408 190,408 C191,406 204,402 206,402 C206,402 207,403 207,403 C208,405 210,434 209,435 C208,436 207,437 204,437 C195,439 193,439 192,438 L192,438 M216,434 C215,433 215,430 214,416 C214,406 214,398 214,398 C215,396 219,395 225,394 L231,394 L232,397 C232,403 233,433 233,433 C232,434 229,434 225,434 C219,435 217,435 216,434 L216,434 M240,432 C239,431 238,427 238,412 C237,390 236,391 245,391 C255,390 255,390 256,399 C257,411 258,431 256,432 C256,432 252,432 248,433 C242,433 241,433 240,432 L240,432 M262,431 C262,430 261,426 261,420 C261,415 260,406 260,401 C259,389 259,389 268,390 C273,391 276,392 276,392 C277,393 278,397 278,411 C279,422 279,429 279,429 C278,430 276,430 273,430 C270,431 267,431 266,431 C264,432 263,431 262,431 L262,431 M167,408 C166,407 166,402 165,395 C164,386 164,384 165,383 C166,383 170,383 174,383 C181,383 182,383 182,384 C183,387 184,394 184,399 L185,405 L182,406 C177,408 168,409 167,408 L167,408 M189,402 C188,398 188,369 188,368 C189,367 204,367 204,368 C205,369 206,375 206,383 C206,399 207,398 198,401 C190,404 190,404 189,402 L189,402 M212,392 C212,391 212,384 211,377 C211,369 210,359 210,355 C210,348 210,346 210,346 C212,345 227,345 228,346 C228,347 230,388 229,388 C229,389 226,390 222,391 C219,392 215,393 214,393 C213,394 213,393 212,392 L212,392 M236,387 C236,386 236,381 235,375 L235,365 L243,365 C247,365 251,365 251,365 C253,366 254,388 252,388 C252,388 248,388 244,388 C237,388 236,388 236,387 L236,387 M265,387 L259,387 L259,381 L259,375 L266,375 C276,375 276,375 276,382 C276,387 276,388 272,388 C271,388 268,387 265,387 M153,351 C152,350 152,349 152,349 C152,348 153,346 156,344 C160,339 164,334 166,330 C166,327 166,327 165,324 C162,318 157,312 151,308 C145,303 139,301 130,299 L125,299 L117,302 C109,306 108,306 104,306 C94,306 87,303 80,296 C74,290 69,280 69,272 C69,270 71,267 74,268 C75,268 76,269 76,274 C77,278 78,280 84,284 C89,288 106,297 109,297 C110,297 114,296 118,294 C127,290 134,288 144,289 C150,289 152,289 156,291 C161,294 167,299 170,304 C176,313 176,325 171,335 C167,343 158,352 156,352 C155,352 154,352 153,351 L153,351 M273,346 C267,339 264,336 262,330 C254,314 261,296 276,289 C283,286 290,286 300,288 C314,292 324,290 336,282 C342,278 347,270 348,262 C349,258 351,256 353,258 C356,259 356,261 356,267 C355,274 353,277 349,282 C345,286 335,293 334,293 C333,293 330,294 328,295 C319,298 312,298 305,297 C294,295 294,295 289,297 C284,299 276,305 273,309 C270,313 266,320 266,322 C266,325 271,332 276,338 C282,345 283,347 280,349 C278,350 277,350 273,346 L273,346 M189,326 C180,323 178,315 181,296 C182,285 186,271 191,262 C192,260 194,255 195,251 C200,240 204,236 208,233 C210,232 217,232 219,233 C223,235 228,243 234,256 C236,261 240,270 243,278 C250,293 252,297 251,306 C251,314 250,317 245,321 C242,324 238,325 234,324 C228,322 224,318 220,312 C215,305 213,304 210,307 C208,309 205,314 204,317 C204,318 203,320 201,322 C198,326 194,327 189,326 L189,326 M102,284 C97,283 93,281 89,277 C84,272 82,268 80,260 C77,246 80,237 92,229 C97,226 97,225 99,218 C102,209 109,201 118,197 C124,194 124,194 134,194 L143,194 L149,197 C152,198 156,201 158,202 C164,208 170,219 172,230 C173,233 174,235 174,235 C175,235 179,230 182,225 C185,222 188,215 189,211 C191,206 192,204 195,205 C198,207 198,210 192,222 C188,231 183,238 170,249 C151,266 132,279 120,283 C115,284 107,285 102,284 L102,284 M305,277 C295,273 274,261 260,250 C243,237 230,223 226,211 C224,207 224,205 226,204 C229,202 230,204 234,210 C238,219 248,232 250,231 C250,231 251,229 251,226 C252,216 260,201 269,194 C274,191 277,189 283,188 C292,186 307,191 316,197 C322,202 327,210 327,215 C327,216 328,217 330,219 C344,227 348,246 341,262 C337,271 333,274 324,277 C317,279 311,279 305,277 M159,438 C161,437 161,437 160,434 C160,432 160,427 160,424 L159,417 L153,417 L148,416 L148,421 C148,423 149,428 149,431 L150,438 L153,438 C155,438 157,438 159,438 M296,425 L300,425 L299,420 C299,418 298,413 298,408 L298,400 L292,398 C289,397 287,396 286,397 C286,398 286,402 286,410 C287,418 287,424 287,425 C287,426 288,427 290,426 C291,426 294,426 296,425 L296,425 M56,186 C67,183 92,170 110,158 C118,152 138,138 149,129 C151,127 154,125 156,123 C158,122 162,118 166,115 C170,112 178,106 184,101 C194,94 200,88 204,84 C205,83 206,82 207,82 C208,82 214,88 220,94 C221,96 222,97 222,96 C223,96 226,73 228,59 C229,55 229,51 230,49 L230,47 L215,46 C190,46 177,46 177,47 C177,47 179,51 181,54 C184,58 186,62 186,62 C186,63 179,71 169,80 C165,84 155,93 148,100 C141,107 131,115 127,119 C113,130 90,144 71,154 C50,164 40,166 32,162 C27,159 25,156 25,150 C25,148 25,146 25,146 C25,146 24,147 22,148 C16,156 12,167 14,174 C15,181 21,187 28,188 C35,189 48,188 56,186 L56,186 M343,181 C350,178 356,175 364,169 C377,158 383,150 389,136 L392,129 L392,117 C392,107 392,105 390,98 C384,76 376,67 358,60 C350,57 339,54 333,53 C326,53 326,52 333,59 C338,65 344,72 349,78 C352,82 352,82 355,83 C361,84 368,88 372,93 C378,99 380,103 380,112 C380,125 375,137 366,148 C360,156 346,170 341,174 C337,177 337,177 337,180 C337,184 337,184 343,181 L343,181';
const SKULL_OUTER = SKULL.slice(0, SKULL.indexOf('M', 1));

const SkullSticker = ({ size = 56 }: { size?: number }) => (
	<svg viewBox="-12 -12 424 536" width={size} height={Math.round(size * 536 / 424)} role="img" aria-label="Greyskull skull logo" style={{ display: 'block', filter: 'drop-shadow(0 3px 0 rgba(0,0,0,0.45)) drop-shadow(0 0 10px rgba(168,85,247,0.55))', transform: 'rotate(-6deg)', flexShrink: 0 }}>
		<path d={SKULL_OUTER} fill="#ffffff" stroke="#ffffff" strokeWidth="22" strokeLinejoin="round" />
		<path d={SKULL} fill="#4a0099" />
	</svg>
);

const LOGO_TEXT = 'M434,460 C434,459 436,454 443,434 C445,430 447,424 448,421 C449,419 451,414 452,411 C454,408 456,402 457,399 C459,395 463,384 466,374 L473,357 L480,357 L487,357 L489,362 C490,365 492,369 493,372 C494,374 497,381 499,387 C502,393 505,400 506,403 C507,407 514,423 525,452 C527,455 528,459 528,459 C528,460 527,460 522,460 C515,460 516,461 510,445 C507,439 505,433 505,432 C504,432 499,432 480,432 L456,432 L452,444 C450,450 447,457 447,458 L445,461 L440,461 C435,461 434,461 434,460 L434,460 M500,420 C500,420 499,416 497,412 C494,402 491,395 486,382 C484,377 482,372 481,371 C480,370 480,370 480,371 C478,373 461,420 461,421 C461,421 470,421 480,421 C497,421 499,421 500,420 M594,457 C593,455 593,431 593,405 L594,356 L599,356 C604,355 605,356 606,357 C607,358 618,373 644,410 C648,415 654,424 657,429 C664,438 665,440 665,438 C665,437 665,419 665,396 L665,355 L671,355 L676,355 L677,386 C677,402 677,426 677,437 C677,462 678,460 671,460 C667,460 666,459 665,458 C663,457 646,432 613,384 C609,379 606,376 606,376 C605,376 605,382 605,418 L606,460 L600,460 L594,460 L594,457 M744,458 C744,457 745,454 746,451 C747,447 752,434 757,422 C776,372 782,356 783,355 C784,354 786,354 790,354 C795,354 796,354 797,356 C797,356 806,376 815,400 C837,455 838,456 837,457 C837,458 827,459 826,457 C825,457 823,451 820,444 C818,438 815,432 815,431 L814,429 L790,429 C777,429 767,430 766,430 C766,430 764,436 761,443 C758,451 756,457 755,458 C754,459 744,459 744,458 L744,458 M809,419 C810,418 809,416 799,389 C797,385 795,378 794,375 C791,369 790,367 789,368 C789,369 771,417 771,418 C771,419 773,419 790,419 C800,419 809,419 809,419 L809,419 M903,424 C903,406 903,382 903,372 L903,354 L908,354 C911,354 913,354 913,355 C914,355 914,361 915,389 C915,407 915,428 915,435 L916,448 L945,448 L975,448 L975,452 C976,455 975,456 974,457 C973,458 965,458 938,458 L904,458 L903,424 M1075,436 L1075,414 L1073,411 C1071,409 1063,397 1053,383 C1044,369 1036,357 1035,356 C1034,355 1034,354 1034,354 C1034,354 1037,353 1041,353 L1047,353 L1064,378 C1072,391 1080,402 1080,402 C1081,403 1082,402 1087,395 C1096,380 1111,358 1112,355 L1114,353 L1121,353 C1124,353 1127,353 1127,353 C1127,354 1121,363 1114,374 C1106,385 1097,399 1093,405 L1087,415 L1087,436 L1087,457 L1081,457 L1075,457 L1075,436 L1075,436 M1224,455 C1224,455 1223,442 1223,409 C1223,384 1222,363 1222,362 C1222,362 1214,362 1204,362 L1186,362 L1186,357 L1186,352 L1227,352 C1250,351 1269,351 1269,352 C1271,352 1272,359 1270,361 C1269,362 1265,362 1252,362 C1239,362 1235,362 1235,363 C1235,363 1235,384 1235,409 C1235,448 1235,455 1234,455 C1233,456 1225,456 1224,455 L1224,455 M1464,456 C1445,452 1431,440 1426,421 C1424,412 1423,397 1425,387 C1429,367 1443,353 1460,349 C1467,348 1478,348 1485,349 C1499,352 1511,363 1515,376 C1515,378 1516,380 1515,381 C1515,381 1513,381 1510,381 L1505,381 L1504,379 C1502,374 1500,371 1498,368 C1491,360 1476,356 1463,359 C1442,364 1432,386 1437,416 C1438,422 1443,432 1447,436 C1456,445 1472,448 1486,443 C1494,440 1502,432 1505,423 C1506,419 1507,418 1512,418 C1517,418 1518,418 1516,423 C1514,431 1511,437 1505,443 C1498,449 1493,452 1486,454 C1482,455 1468,456 1464,456 L1464,456 M1339,404 C1339,376 1339,352 1339,352 C1340,351 1342,351 1345,351 L1350,351 L1351,385 C1351,404 1351,427 1351,437 L1351,455 L1346,455 L1340,455 L1339,404 L1339,404 M1613,454 C1607,453 1601,450 1597,447 C1590,442 1584,432 1584,423 L1584,419 L1588,419 C1592,419 1593,419 1594,419 C1594,420 1595,423 1596,425 C1598,435 1605,441 1615,443 C1629,447 1646,442 1651,435 C1655,429 1654,420 1649,415 C1645,411 1640,409 1630,406 C1599,397 1597,396 1593,392 C1588,387 1586,383 1586,377 C1585,366 1588,359 1596,354 C1603,349 1611,347 1621,347 C1640,346 1653,352 1659,366 C1661,370 1662,372 1662,375 L1662,379 L1657,379 L1652,379 L1650,374 C1646,365 1643,362 1635,359 C1630,357 1615,357 1609,359 C1604,361 1601,363 1599,367 C1595,375 1598,383 1607,388 C1609,388 1617,391 1626,394 C1648,400 1653,403 1659,409 C1664,414 1665,417 1665,426 C1665,432 1665,434 1663,437 C1660,443 1656,446 1650,450 C1647,451 1642,453 1639,453 C1633,455 1618,455 1613,454 L1613,454 M433,312 C430,310 430,306 433,304 L435,302 L1043,302 L1651,302 L1653,304 C1655,306 1655,310 1653,312 L1651,314 L1043,314 L435,314 L433,312 M463,268 C452,265 446,258 444,247 C443,244 443,216 443,158 L444,74 L446,69 C448,66 450,63 452,62 C459,57 459,57 497,57 L530,57 L534,76 C536,87 538,97 538,97 C537,97 527,98 513,98 C500,98 489,98 489,98 C488,99 488,112 488,164 L488,229 L498,229 L509,229 L509,188 L509,146 L530,146 L551,146 L552,208 L552,269 L509,269 C476,269 466,269 463,268 L463,268 M589,163 L589,57 L635,57 L681,57 L685,59 C693,63 697,68 699,77 C700,80 700,97 700,135 L699,188 L697,192 C695,197 690,201 685,201 C684,202 682,202 682,203 C682,203 686,218 692,235 C698,253 703,267 703,268 C703,269 700,269 680,269 L657,269 L656,266 C655,263 639,209 637,204 C637,203 636,202 635,202 L633,202 L633,236 L633,269 L611,269 L589,269 L589,163 M654,166 C656,165 656,164 656,131 C656,106 656,97 655,96 C654,96 651,95 643,95 L633,95 L633,130 C633,150 633,166 633,166 C634,167 653,167 654,166 L654,166 M738,163 L738,57 L780,57 L822,57 L823,60 C825,70 830,95 830,96 C830,97 827,98 807,98 L784,98 L784,122 L784,146 L801,146 L819,146 L819,165 L819,184 L802,184 L784,184 L784,206 L784,228 L806,228 C818,228 828,228 828,229 C828,229 826,238 824,249 L821,269 L780,269 L738,269 L738,163 M899,242 L899,215 L879,137 C868,94 859,58 859,58 C859,57 863,57 882,57 L905,57 L911,88 C921,145 923,151 923,150 C923,150 927,129 932,105 C936,80 941,59 941,58 L941,57 L964,57 C985,57 986,57 986,58 C986,58 977,94 966,137 L946,215 L946,242 L946,269 L923,269 L899,269 L899,242 M1025,249 C1022,239 1021,229 1021,229 C1021,229 1031,228 1045,228 C1063,228 1070,228 1070,227 C1071,227 1071,221 1071,205 C1071,186 1071,183 1070,182 C1069,181 1064,181 1050,181 C1035,180 1031,180 1029,179 C1025,177 1022,174 1020,170 L1018,166 L1018,121 L1018,76 L1020,71 C1023,66 1027,61 1033,59 L1037,57 L1072,57 L1107,56 L1110,76 C1112,87 1114,97 1114,97 C1114,97 1102,98 1089,98 C1073,98 1063,98 1062,98 C1061,99 1061,100 1061,120 C1061,133 1061,142 1062,143 C1062,144 1066,144 1082,144 C1104,145 1105,145 1110,150 C1115,156 1114,155 1115,200 C1115,244 1115,249 1112,256 C1109,260 1107,263 1103,265 C1097,269 1093,269 1059,269 L1028,269 L1025,249 L1025,249 M1153,163 L1153,57 L1175,57 L1198,57 L1198,102 L1198,147 L1200,147 C1202,147 1203,147 1203,144 C1204,143 1208,123 1214,100 C1219,78 1224,59 1224,58 C1224,57 1226,57 1247,57 C1259,57 1269,57 1270,57 C1270,57 1264,79 1257,105 C1251,131 1245,153 1245,154 C1245,155 1250,181 1257,212 C1264,242 1269,268 1269,268 C1269,269 1263,269 1245,269 L1221,269 L1221,268 C1221,267 1217,249 1213,228 C1209,207 1206,188 1205,186 L1205,182 L1201,182 L1198,182 L1198,226 L1198,269 L1175,269 L1153,269 L1153,163 M1322,268 C1315,266 1310,263 1306,257 C1302,250 1302,252 1302,150 L1302,57 L1325,57 L1347,57 L1348,143 L1348,230 L1358,230 C1365,230 1367,230 1368,230 C1368,229 1368,190 1368,143 L1368,57 L1391,57 L1414,57 L1414,149 C1414,249 1414,249 1410,256 C1407,263 1400,267 1392,268 C1385,270 1328,269 1322,268 L1322,268 M1452,163 L1452,57 L1474,57 L1497,57 L1497,142 L1497,228 L1518,228 C1539,228 1539,228 1539,230 C1539,231 1534,263 1533,268 L1532,269 L1492,269 L1452,269 L1452,163 M1573,163 L1573,57 L1596,57 L1618,57 L1618,142 L1618,228 L1640,228 C1660,228 1661,228 1661,230 C1661,231 1655,263 1654,268 L1654,269 L1613,269 L1573,269 L1573,163';

const FooterLogo = ({ height = 34 }: { height?: number }) => (
	<svg viewBox="0 0 1672 512" height={height} width={Math.round(height * 1672 / 512)} role="img" aria-label="Greyskull Analytics" style={{ display: 'block' }}>
		<g fill="#ffffff">
			<path d={SKULL} />
			<path d={LOGO_TEXT} />
		</g>
	</svg>
);

// The six pages of the story.
const CHAPTERS = ['The menu', 'The map', 'The face-off', 'The leaders', 'Your local', 'The trend'];

type Row = Record<string, unknown>;
type Q = { data?: unknown; isPending: boolean; isError: boolean; error: unknown };
const asRows = (q: { data?: unknown }): Row[] => (Array.isArray(q.data) ? (q.data as Row[]) : []);

// A d3 "scale" turns a number into a colour.
const ratingScale = d3.scaleLinear<string>().domain([3, 4, 5]).range([C.red, C.yellow, C.mint]).clamp(true);
const poorScale = d3.scaleLinear<string>().domain([0, 8, 25]).range([C.mint, C.yellow, C.red]).clamp(true);

// Styles written as JavaScript objects.
const panel: React.CSSProperties = { background: C.panel, border: `1px solid ${C.line}`, borderRadius: 14, padding: 16, minWidth: 0, overflowX: 'auto' };
const chip = (active: boolean): React.CSSProperties => ({
	padding: '5px 14px', borderRadius: 999, fontSize: 13, fontWeight: 700, cursor: 'pointer', whiteSpace: 'nowrap',
	border: `1px solid ${active ? C.yellow : C.line}`, background: active ? C.yellow : 'transparent', color: active ? C.ink : C.text,
});
const bigBtn: React.CSSProperties = {
	padding: '10px 20px', borderRadius: 999, fontFamily: HEAD, fontWeight: 400, fontSize: 18, letterSpacing: 1, textTransform: 'uppercase', cursor: 'pointer',
	background: C.mint, color: C.ink, border: 'none',
};

// A "component" is a function that returns a piece of screen. Skeleton is the grey loading box.
function Skeleton({ h }: { h: number }) {
	return <div className="animate-pulse" style={{ height: h, borderRadius: 10, background: 'rgba(255,255,255,0.07)' }} />;
}
function Heading({ children, colour }: { children: React.ReactNode; colour?: string }) {
	return <h2 style={{ fontFamily: HEAD, fontWeight: 400, letterSpacing: 1, fontSize: 22, textTransform: 'uppercase', color: colour ?? C.text, margin: '0 0 10px' }}>{children}</h2>;
}
function Story({ kicker, title, children }: { kicker: string; title: string; children: React.ReactNode }) {
	return (
		<div style={{ marginBottom: 14 }}>
			<p style={{ fontSize: 12, fontWeight: 700, letterSpacing: 2, textTransform: 'uppercase', color: C.yellow, margin: 0 }}>{kicker}</p>
			<h2 style={{ fontFamily: HEAD, fontWeight: 400, fontSize: 'clamp(28px, 7vw, 40px)', lineHeight: 1.05, textTransform: 'uppercase', margin: '4px 0 8px' }}>{title}</h2>
			<p style={{ color: C.muted, fontSize: 15, lineHeight: 1.5, margin: 0, maxWidth: 640 }}>{children}</p>
		</div>
	);
}
function Err({ q }: { q: Q }) {
	return <p role="alert" style={{ color: C.red }}>{String(q.error)}</p>;
}

// A reusable table, used twice: best and worst authorities. Its inputs are called "props".
function Leaderboard({ q, title, colour, col, label, emoji, focus }: { q: Q; title: string; colour: string; col: string; label: string; emoji: string; focus: string }) {
	return (
		<section style={panel}>
			<Heading colour={colour}>{emoji} {title}</Heading>
			{q.isPending ? <Skeleton h={200} /> : q.isError ? <Err q={q} /> : (
				<table style={{ width: '100%', fontSize: 13, borderCollapse: 'collapse' }}>
					<thead><tr style={{ color: C.muted, textAlign: 'left' }}><th>#</th><th>Authority</th><th>Places</th><th>Avg</th><th>{label}</th></tr></thead>
					<tbody>{asRows(q).map((r, i) => (
						<tr key={String(r.la)} style={{ borderTop: `1px solid ${C.line}`, background: String(r.la) === focus ? 'rgba(242,200,17,0.18)' : 'transparent' }}>
							<td style={{ color: colour, fontWeight: 700 }}>{i + 1}</td>
							<td>{String(r.la)}</td><td>{N(r.n)}</td><td>{N(r.avg_rating).toFixed(2)}</td>
							<td style={{ color: colour, fontWeight: 700 }}>{N(r[col])}%</td>
						</tr>
					))}</tbody>
				</table>
			)}
		</section>
	);
}

// A map drawn by hand in SVG. d3 "projects" latitude and longitude onto x and y,
// then we draw one circle per patch: size for how many places, colour for rating.
function DuckMap({ cells, mode, focus, region, onHover, onSelect }: { cells: Row[]; mode: string; focus: string; region: string; onHover: (r: Row | null) => void; onSelect: (la: string) => void }) {
	const W = 360;
	const H = 470;
	if (cells.length === 0) return <div style={{ height: H }} />;
	const pts = cells.map((c) => [N(c.lng), N(c.lat)]);
	const proj = d3.geoMercator().fitExtent([[16, 16], [W - 16, H - 16]], { type: 'MultiPoint', coordinates: pts } as never);
	const sorted = [...cells].sort((a, b) => N(b.n) - N(a.n));
	return (
		<svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', maxHeight: 470 }} onMouseLeave={() => onHover(null)}>
			{sorted.map((c, i) => {
				const xy = proj([N(c.lng), N(c.lat)]);
				if (!xy) return null;
				const colour = mode === 'poor' ? poorScale(N(c.pct_poor)) : ratingScale(N(c.avg_rating));
				const r = Math.min(10, 2 + Math.sqrt(N(c.n)) * 0.9);
				const sel = focus !== '' && String(c.la) === focus;
				const dim = (focus !== '' && !sel) || (region !== '' && String(c.region) !== region);
				return (
					<circle key={i} cx={xy[0]} cy={xy[1]} r={sel ? r + 1.5 : r} fill={colour} fillOpacity={dim ? 0.2 : 0.9}
						stroke={sel ? C.yellow : C.ink} strokeWidth={sel ? 1.6 : 0.6} style={{ cursor: 'pointer' }}
						onMouseEnter={() => onHover(c)} onClick={() => { onHover(c); onSelect(String(c.la)); }} />
				);
			})}
		</svg>
	);
}

// The dashboard itself.
export default function CrispyDuck() {
	// STATE: values that can change while you use the page. Each line gives the
	// current value and a function to set it. useDiveState is remembered by the Dive;
	// useState is forgotten on reload.
	const [tierKey, setTierKey] = useDiveState<string>('tier', 'All');
	const [chapter, setChapter] = useDiveState<number>('chapter', 0);
	// The chosen area: '' for everywhere, 'r:London' for a region, 'a:Preston' for one authority.
	const [area, setArea] = useDiveState<string>('focus', '');
	const [mapMode, setMapMode] = useDiveState<string>('mapMode', 'rating');
	const [q, setQ] = useDiveState<string>('q', '');
	const [worstFirst, setWorstFirst] = useDiveState<boolean>('worstFirst', false);
	const [draft, setDraft] = useState('');
	const [hover, setHover] = useState<Row | null>(null);
	const [exportMsg, setExportMsg] = useState('');
	const { exportQuery } = useExport();
	const areaName = area.slice(2);
	const authority = area.startsWith('a:') ? areaName : '';
	const inArea = area === '' ? '' : ` in ${areaName}`;
	// Added to the end of a query's WHERE. Every table it is used on has both columns.
	const areaSql = area === '' ? '' : ` AND ${authority ? 'LocalAuthorityName' : 'Region'} = '${esc(areaName)}'`;

	// Turn the choices into a SQL WHERE condition shared by the queries below.
	const tiers = TIERS[tierKey] ?? TIERS['All'];
	const baseWhere = `hygiene_rating IS NOT NULL AND confidence_tier IN (${tiers.map((t) => `'${t}'`).join(',')})`;
	const where = `${baseWhere}${areaSql}`;
	const term = esc(q.trim());
	const searchWhere = term.length >= 2 ? `${where} AND (PostCode ILIKE '%${term}%' OR LocalAuthorityName ILIKE '%${term}%' OR BusinessName ILIKE '%${term}%')` : where;
	const ch = Math.min(Math.max(N(chapter), 0), CHAPTERS.length - 1);

	// Only the content below the header scrolls. Start each chapter at its top.
	const scroller = useRef<HTMLDivElement>(null);
	useEffect(() => { scroller.current?.scrollTo({ top: 0 }); }, [ch]);

	// The dropdown's choices: every region, with its authorities.
	const areasQ = useSQLQuery(`SELECT DISTINCT Region AS region, LocalAuthorityName AS la FROM ${T} WHERE Region IS NOT NULL ORDER BY 1, 2`);
	const regions = d3.group(asRows(areasQ), (r) => String(r.region));
	// Leaderboards compare authorities, so a chosen authority is ranked within its own region.
	const region = area.startsWith('r:') ? areaName : String(asRows(areasQ).find((r) => String(r.la) === authority)?.region ?? '');
	const boardWhere = region ? `${baseWhere} AND Region = '${esc(region)}'` : baseWhere;

	// QUERIES. useSQLQuery runs the SQL and re-runs it when the text changes. While
	// waiting, "isPending" is true, so the screen can show a placeholder.
	const kpi = useSQLQuery(`
		SELECT count(*) AS n, round(avg(hygiene_rating),2) AS avg_rating,
		  round(100.0*count(*) FILTER (WHERE hygiene_rating=5)/count(*),1) AS pct5,
		  round(100.0*count(*) FILTER (WHERE hygiene_rating<=2)/count(*),1) AS pct_poor
		FROM ${T} WHERE ${where}`);
	// Group places into H3 hexagons, one dot each on the map.
	const cellsQ = useSQLQuery(`
		SELECT round(h3_cell_to_lat(c),4) AS lat, round(h3_cell_to_lng(c),4) AS lng, n, avg_rating, pct_poor, la, region FROM (
		  SELECT h3_latlng_to_cell(lat, lon, 6) AS c, count(*) AS n, round(avg(hygiene_rating),2) AS avg_rating,
		    round(100.0*count(*) FILTER (WHERE hygiene_rating<=2)/count(*),0) AS pct_poor, mode(LocalAuthorityName) AS la, mode(Region) AS region
		  FROM ${T} WHERE lat IS NOT NULL AND ${baseWhere} GROUP BY 1)`);
	const cuisineQ = useSQLQuery(`SELECT cuisine, sum(n) AS n, round(sum(rating_sum)/sum(n),3) AS avg_rating
		FROM ${CUISINE} WHERE true${areaSql} GROUP BY cuisine HAVING sum(n)>=5 ORDER BY avg_rating ASC`);
	const crispy = useSQLQuery(`
		SELECT LocalAuthorityName AS la, count(*) AS n, round(avg(hygiene_rating),2) AS avg_rating,
		  round(100.0*count(*) FILTER (WHERE hygiene_rating=5)/count(*),0) AS pct5
		FROM ${T} WHERE ${boardWhere} GROUP BY 1 HAVING count(*)>=15 ORDER BY avg_rating DESC, n DESC LIMIT 7`);
	const crusty = useSQLQuery(`
		SELECT LocalAuthorityName AS la, count(*) AS n, round(avg(hygiene_rating),2) AS avg_rating,
		  round(100.0*count(*) FILTER (WHERE hygiene_rating<=2)/count(*),0) AS pct_poor
		FROM ${T} WHERE ${boardWhere} GROUP BY 1 HAVING count(*)>=15 ORDER BY avg_rating ASC, n DESC LIMIT 7`);
	// A single area has few repeats, so there two places are enough to count.
	const namesQ = useSQLQuery(`SELECT mode(BusinessName) AS name, count(*) AS n, round(avg(hygiene_rating),2) AS avg_rating,
		  round(100.0*count(*) FILTER (WHERE hygiene_rating<=2)/count(*),1) AS pct_poor
		FROM ${T} WHERE ${where} AND name_key <> '' GROUP BY name_key HAVING count(*)>=${area ? 2 : 5} ORDER BY n DESC, name LIMIT 6`);
	const worst = useSQLQuery(`
		SELECT BusinessName AS name, LocalAuthorityName AS la, PostCode AS pc, hygiene_rating AS rating, strftime(RatingDate,'%d %b %Y') AS rated
		FROM ${T} WHERE ${where} AND hygiene_rating<=1 ORDER BY hygiene_rating, RatingDate DESC LIMIT 6`);
	// "enabled" means: only run this when chapter 5 is open.
	const localQ = useSQLQuery(`
		SELECT BusinessName AS name, LocalAuthorityName AS la, PostCode AS pc, hygiene_rating AS rating, strftime(RatingDate,'%d %b %Y') AS rated, confidence_tier AS tier
		FROM ${T} WHERE ${searchWhere} ORDER BY hygiene_rating ${worstFirst ? 'ASC' : 'DESC'}, BusinessName LIMIT 15`, { enabled: ch === 4 });
	const updatedQ = useSQLQuery(`SELECT strftime(max(snapshot_date), '%d %B %Y') AS d FROM ${SNAP}`);
	const updated = (updatedQ.data as { d?: unknown }[] | undefined)?.[0]?.d;
	const trendQ = useSQLQuery(`
		SELECT strftime(snapshot_date,'%d %b %Y') AS d, count(*) AS n, round(avg(hygiene_rating),3) AS avg_rating
		FROM ${SNAP} WHERE true${areaSql} GROUP BY snapshot_date ORDER BY snapshot_date`, { enabled: ch === 5 });

	// Shape the query results into what the screen needs.
	const k = asRows(kpi)[0];
	const cuisines = asRows(cuisineQ);
	const chineseRank = cuisines.findIndex((r) => String(r.cuisine) === 'Chinese') + 1;
	const trendRows = asRows(trendQ);
	const kpis: [string, string, string][] = [
		['Places rated', k ? N(k.n).toLocaleString() : '', C.mint],
		['Average rating', k ? N(k.avg_rating).toFixed(2) : '', C.yellow],
		['Crispy (rated 5)', k ? `${N(k.pct5)}%` : '', C.mint],
		['Crusty (rated 0 to 2)', k ? `${N(k.pct_poor)}%` : '', C.red],
	];

	// "async/await": start the download and wait for it, reporting any error.
	const doExport = async () => {
		setExportMsg('');
		try {
			await exportQuery({
				sql: `SELECT BusinessName, BusinessType, PostCode, LocalAuthorityName, hygiene_rating, strftime(RatingDate,'%Y-%m-%d') AS rating_date, confidence_tier FROM ${T} WHERE ${searchWhere} ORDER BY LocalAuthorityName, BusinessName`,
				format: 'csv',
				filename: 'crispy_duck_chinese_food_hygiene',
			});
			setExportMsg('Download started.');
		} catch (e) {
			setExportMsg(`Export failed: ${String(e)}`);
		}
	};

	// Back and Next buttons, reused at the foot of every chapter.
	const nav = (
		<div style={{ display: 'flex', justifyContent: 'space-between', gap: 10, marginTop: 18 }}>
			{ch > 0 ? <button style={chip(false)} onClick={() => setChapter(ch - 1)}>Back: {CHAPTERS[ch - 1]}</button> : <span />}
			{ch < CHAPTERS.length - 1 ? <button style={bigBtn} onClick={() => setChapter(ch + 1)}>Next: {CHAPTERS[ch + 1]}</button> : <button style={chip(false)} onClick={() => setChapter(0)}>Back to the start</button>}
		</div>
	);

	return (
		<main style={{ background: `radial-gradient(circle at 15% 0%, #2a0a52 0%, ${C.ink} 55%)`, color: C.text, fontFamily: BODY, height: '100vh', width: '100%', boxSizing: 'border-box', overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
			<style>{FONT_CSS}</style>
			{/* THE PAGE. First the title and the chapter buttons, shown on every chapter. */}
			{/* This header never scrolls away. */}
			<header style={{ flexShrink: 0, padding: '10px 16px 6px', borderBottom: `1px solid ${C.line}` }}>
				<div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
					<span className="animate-bounce" style={{ display: 'inline-flex' }}><SkullSticker size={32} /></span>
					<h1 style={{ fontFamily: HEAD, fontWeight: 400, fontSize: 'clamp(20px, 5vw, 30px)', lineHeight: 1, textTransform: 'uppercase', letterSpacing: 1, margin: 0 }}>
						<span style={{ color: C.mint }}>Crispy</span> Duck vs <span style={{ color: C.red }}>Crusty</span> Duck
					</h1>
					{/* The area filter, on every chapter. It turns yellow when something is chosen. */}
					<label style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 6, fontSize: 13, fontWeight: 700, color: C.yellow }}>
						📍 Area
						<select value={area} onChange={(e) => setArea(e.target.value)}
							style={{ padding: '6px 10px', borderRadius: 10, fontSize: 14, fontWeight: 700, maxWidth: 260, border: `2px solid ${area ? C.yellow : C.line}`, background: area ? C.yellow : C.ink, color: area ? C.ink : C.text }}>
							<option value="">All of England and Wales</option>
							{Array.from(regions, ([name, rows]) => (
								<optgroup key={name} label={name}>
									<option value={`r:${name}`}>All of {name}</option>
									{rows.map((r) => <option key={String(r.la)} value={`a:${String(r.la)}`}>{String(r.la)}</option>)}
								</optgroup>
							))}
						</select>
						{area !== '' && <button style={{ ...chip(false), padding: '4px 10px' }} onClick={() => setArea('')}>Clear</button>}
					</label>
				</div>
				<nav style={{ display: 'flex', gap: 8, overflowX: 'auto', marginTop: 8, paddingBottom: 4 }}>
					{CHAPTERS.map((name, i) => (
						<button key={name} onClick={() => setChapter(i)} style={chip(i === ch)}>{i + 1}. {name}</button>
					))}
				</nav>
			</header>

			{/* Everything below the header scrolls. */}
			<div ref={scroller} style={{ flex: 1, minHeight: 0, overflowY: 'auto', overflowX: 'hidden', padding: 16 }}>

			{/* "condition && (...)" draws the block only when the condition is true. Chapter 1: intro, filter, headline numbers. */}
			{ch === 0 && (
				<div>
					<Story kicker="Chapter 1" title="The menu">
						It's Saturday night. All you want is a succulent Chinese meal. But where do you go for that crispy duck and pancakes fix? Which kitchen can you trust, and which one has you worshipping at the porcelain altar by morning?
						<br /><br />
						<strong style={{ color: C.text }}>Crispy duck or crusty duck?</strong>
						<br /><br />
						England and Wales. Thousands of Chinese restaurants and takeaways. One hygiene rating each. Let's find out, one chapter at a time.
					</Story>
					<div style={{ ...panel, marginBottom: 14 }}>
						<Heading>How it works</Heading>
						<ol style={{ margin: 0, paddingLeft: 20, fontSize: 14, color: C.muted, lineHeight: 1.6 }}>
							<li>Take every food business with a Food Standards Agency hygiene rating.</li>
							<li>Match each one to a map listing to work out its cuisine.</li>
							<li>Keep the Chinese ones and rank the lot.</li>
						</ol>
					</div>
					<div style={{ ...panel, marginBottom: 14 }}>
						<p style={{ fontSize: 12, fontWeight: 700, letterSpacing: 1, textTransform: 'uppercase', color: C.yellow, margin: '0 0 6px' }}>How sure are we it's Chinese?</p>
						<div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
							{Object.keys(TIERS).map((t) => (<button key={t} onClick={() => setTierKey(t)} style={chip(t === tierKey)}>{t}</button>))}
						</div>
						<p style={{ fontSize: 13, margin: '8px 0 4px' }}>{TIER_HELP[tierKey] ?? TIER_HELP['All']}</p>
						<details style={{ fontSize: 12, color: C.muted }}>
							<summary style={{ cursor: 'pointer', color: C.mint }}>How do we know it's Chinese?</summary>
							<p style={{ margin: '6px 0 0' }}>The Food Standards Agency data has hygiene ratings but no cuisine. So each business is matched to Overture Maps by location and name, and takes its cuisine from the map listing. Where there is no match, a Chinese sounding name is used as a guess. This filter just decides how strict to be.</p>
						</details>
					</div>
					<div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: 14 }}>
						{kpis.map(([label, value, colour]) => (
							<div key={label} style={{ ...panel, padding: 14 }}>
								{kpi.isPending ? <div className="animate-pulse" style={{ height: 44, width: 90, borderRadius: 8, background: 'rgba(255,255,255,0.1)' }} /> : (
									<p style={{ fontFamily: HEAD, fontWeight: 400, fontSize: 44, lineHeight: 1, color: colour, margin: 0 }}>{value}</p>
								)}
								<p style={{ color: C.muted, fontSize: 12, margin: '6px 0 0' }}>{label}</p>
							</div>
						))}
					</div>
					{nav}
				</div>
			)}

			{/* Chapter 2: the map. */}
			{ch === 1 && (
				<div>
					<Story kicker="Chapter 2" title="The map">
						Every dot is a patch of England or Wales with Chinese places in it. Big dot, more places. Tap a dot, or use the Area list at the top, to focus the whole tour on one place.
					</Story>
					<section style={panel}>
						<div style={{ display: 'flex', gap: 8, marginBottom: 8 }}>
							<button style={chip(mapMode === 'rating')} onClick={() => setMapMode('rating')}>Avg rating</button>
							<button style={chip(mapMode === 'poor')} onClick={() => setMapMode('poor')}>% crusty</button>
						</div>
						{cellsQ.isPending ? <Skeleton h={420} /> : cellsQ.isError ? <Err q={cellsQ} /> : (
							<DuckMap cells={asRows(cellsQ)} mode={mapMode} focus={authority} region={authority ? '' : region} onHover={setHover} onSelect={(la) => setArea(`a:${la}`)} />
						)}
						<p style={{ fontSize: 12, color: C.muted, minHeight: 32, margin: '6px 0 0' }}>
							{hover ? `${String(hover.la)} area: ${N(hover.n)} places, avg ${N(hover.avg_rating).toFixed(2)}, ${N(hover.pct_poor)}% crusty` : 'Each dot is a patch of about 36 km². Tap one to focus.'}
						</p>
						<div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 11, color: C.muted }}>
							<span>{mapMode === 'poor' ? 'Few crusty' : 'Crusty'}</span>
							<div style={{ flex: 1, height: 6, borderRadius: 3, background: mapMode === 'poor' ? `linear-gradient(90deg, ${C.mint}, ${C.yellow}, ${C.red})` : `linear-gradient(90deg, ${C.red}, ${C.yellow}, ${C.mint})` }} />
							<span>{mapMode === 'poor' ? 'Lots crusty' : 'Crispy'}</span>
						</div>
					</section>
					{nav}
				</div>
			)}

			{/* Chapter 3: bar chart by cuisine, drawn with recharts. */}
			{ch === 2 && (
				<div>
					<Story kicker="Chapter 3" title="The face-off">
						Is Chinese food unusually risky? I ran the same match on other cuisines to find out. {chineseRank > 0 ? `${area ? `In ${areaName}, ` : ''}Chinese ranks ${chineseRank} of ${cuisines.length} by average rating, where 1 is the lowest.` : ''}
					</Story>
					<section style={panel}>
						<Heading>Average hygiene rating by cuisine{inArea}</Heading>
						{cuisineQ.isPending ? <Skeleton h={320} /> : cuisineQ.isError ? <Err q={cuisineQ} /> : (
							<ResponsiveContainer width="100%" height={320}>
								<BarChart layout="vertical" data={cuisines.map((r) => ({ cuisine: String(r.cuisine), avg: N(r.avg_rating), n: N(r.n) }))} margin={{ left: 10, right: 20 }}>
									<XAxis type="number" domain={[(min: number) => Math.min(3.5, Math.floor(min * 2) / 2), 5]} stroke={C.muted} fontSize={11} />
									<YAxis type="category" dataKey="cuisine" stroke={C.muted} fontSize={12} width={90} />
									<Tooltip contentStyle={{ background: C.ink, border: `1px solid ${C.line}`, color: C.text }} />
									<Bar dataKey="avg" radius={[0, 4, 4, 0]}>
										{cuisines.map((r) => <Cell key={String(r.cuisine)} fill={String(r.cuisine) === 'Chinese' ? C.yellow : C.blue} />)}
									</Bar>
								</BarChart>
							</ResponsiveContainer>
						)}
						<p style={{ fontSize: 12, color: C.muted, margin: '6px 0 0' }}>Uses places matched to a map listing with a close name. It ignores the filter on chapter 1. Cuisines with fewer than 5 places here are left out. The axis does not start at zero.</p>
					</section>
					{nav}
				</div>
			)}

			{/* Chapter 4: leaderboards. ".map()" turns each row of data into a row of the table. */}
			{ch === 3 && (
				<div>
					<Story kicker="Chapter 4" title="The leaders">
						The best and worst local authorities, the most common names on the high street and the places that scored 0 or 1. Authorities need 15 or more places to rank.{region ? ` The leaderboards show ${region}.` : ''}
					</Story>
					<div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 300px), 1fr))', gap: 14, marginBottom: 14 }}>
						<Leaderboard q={crispy} title="Crispy Duck" colour={C.mint} col="pct5" label="% rated 5" emoji="🏆" focus={authority} />
						<Leaderboard q={crusty} title="Crusty Duck" colour={C.red} col="pct_poor" label="% crusty" emoji="🔥" focus={authority} />
					</div>
					<div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 300px), 1fr))', gap: 14 }}>
						<section style={panel}>
							<Heading>Same name, many ducks{inArea}</Heading>
							{namesQ.isPending ? <Skeleton h={180} /> : namesQ.isError ? <Err q={namesQ} /> : (
								<>
									<table style={{ width: '100%', fontSize: 13, borderCollapse: 'collapse' }}>
										<thead><tr style={{ color: C.muted, textAlign: 'left' }}><th>Name</th><th>Places</th><th>Avg</th><th>% crusty</th></tr></thead>
										<tbody>{asRows(namesQ).map((r) => (
											<tr key={String(r.name)} style={{ borderTop: `1px solid ${C.line}` }}>
												<td>{String(r.name)}</td><td>{N(r.n)}</td><td>{N(r.avg_rating).toFixed(2)}</td><td>{N(r.pct_poor)}%</td>
											</tr>
										))}</tbody>
									</table>
									{asRows(namesQ).length === 0 && <p style={{ fontSize: 13, color: C.muted }}>No name is used twice here.</p>}
								</>
							)}
						</section>
						<section style={panel}>
							<Heading colour={C.red}>💀 Hall of shame{inArea}</Heading>
							{worst.isPending ? <Skeleton h={180} /> : worst.isError ? <Err q={worst} /> : (
								<>
									<table style={{ width: '100%', fontSize: 12, borderCollapse: 'collapse' }}>
										<thead><tr style={{ color: C.muted, textAlign: 'left' }}><th>Business</th><th>Authority</th><th>Rating</th><th>Rated</th></tr></thead>
										<tbody>{asRows(worst).map((r, i) => (
											<tr key={i} style={{ borderTop: `1px solid ${C.line}` }}>
												<td>{String(r.name)}</td><td>{String(r.la)}</td>
												<td style={{ color: C.red, fontWeight: 700 }}>{N(r.rating)}</td><td>{String(r.rated)}</td>
											</tr>
										))}</tbody>
									</table>
									{asRows(worst).length === 0 && <p style={{ fontSize: 13, color: C.muted }}>Nobody here scored 0 or 1.</p>}
								</>
							)}
						</section>
					</div>
					{nav}
				</div>
			)}

			{/* Chapter 5: search box, results and CSV download. */}
			{ch === 4 && (
				<div>
					<Story kicker="Chapter 5" title="Check your local">
						Type a postcode, town, authority or business name. I will show you what the Chinese places around you scored.
					</Story>
					<section style={panel}>
						<form onSubmit={(e) => { e.preventDefault(); setQ(draft.trim()); }} style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 10 }}>
							<input value={draft} onChange={(e) => setDraft(e.target.value)} placeholder="e.g. PR1, Preston, Golden Dragon"
								style={{ flex: 1, minWidth: 180, padding: '8px 12px', borderRadius: 10, border: `1px solid ${C.line}`, background: C.ink, color: C.text, fontSize: 14 }} />
							<button type="submit" style={bigBtn}>Search</button>
							{q !== '' && <button type="button" style={chip(false)} onClick={() => { setQ(''); setDraft(''); }}>Clear</button>}
						</form>
						<div style={{ display: 'flex', gap: 8, marginBottom: 8, flexWrap: 'wrap' }}>
							<button style={chip(!worstFirst)} onClick={() => setWorstFirst(false)}>Best first</button>
							<button style={chip(worstFirst)} onClick={() => setWorstFirst(true)}>Worst first</button>
							<button style={chip(false)} onClick={doExport}>Download CSV</button>
						</div>
						{exportMsg !== '' && <p style={{ fontSize: 12, color: C.muted, margin: '0 0 8px' }}>{exportMsg}</p>}
						{localQ.isPending ? <Skeleton h={260} /> : localQ.isError ? <Err q={localQ} /> : (
							<table style={{ width: '100%', fontSize: 12, borderCollapse: 'collapse' }}>
								<thead><tr style={{ color: C.muted, textAlign: 'left' }}><th>Business</th><th>Authority</th><th>Postcode</th><th>Rating</th><th>Rated</th></tr></thead>
								<tbody>{asRows(localQ).map((r, i) => (
									<tr key={i} style={{ borderTop: `1px solid ${C.line}` }}>
										<td>{String(r.name)}</td><td>{String(r.la)}</td><td>{String(r.pc)}</td>
										<td style={{ fontWeight: 700, color: N(r.rating) >= 5 ? C.mint : N(r.rating) <= 2 ? C.red : C.yellow }}>{N(r.rating)}</td><td>{String(r.rated)}</td>
									</tr>
								))}</tbody>
							</table>
						)}
						<p style={{ fontSize: 12, color: C.muted, margin: '8px 0 0' }}>Shows 15 rows. The download has the full list for your search and filter.</p>
					</section>
					{nav}
				</div>
			)}

			{/* Chapter 6: the trend, which needs at least two snapshots to draw a line. */}
			{ch === 5 && (
				<div>
					<Story kicker="Chapter 6" title="The trend">
						Ratings change. The Food Standards Agency only publishes the current picture, so I am saving a snapshot of my own to see who improves and who slips.
					</Story>
					<section style={panel}>
						{trendQ.isPending ? <Skeleton h={200} /> : trendQ.isError ? <Err q={trendQ} /> : trendRows.length < 2 ? (
							<div>
								<Heading>Snapshot 1 is saved</Heading>
								<p style={{ fontSize: 14, color: C.muted, lineHeight: 1.5, margin: 0 }}>
									{trendRows[0] ? `On ${String(trendRows[0].d)} I saved ${N(trendRows[0].n).toLocaleString()} ratings with an average of ${N(trendRows[0].avg_rating).toFixed(2)}. ` : ''}
									The data refreshes on the 1st of every month. Once there are two snapshots, this chapter turns into a line chart.
								</p>
							</div>
						) : (
							<div>
								<Heading>Average rating by snapshot{inArea}</Heading>
								<ResponsiveContainer width="100%" height={220}>
									<LineChart data={trendRows.map((r) => ({ d: String(r.d), avg: N(r.avg_rating) }))}>
										<XAxis dataKey="d" stroke={C.muted} fontSize={11} />
										<YAxis domain={['auto', 'auto']} stroke={C.muted} fontSize={11} />
										<Tooltip contentStyle={{ background: C.ink, border: `1px solid ${C.line}`, color: C.text }} />
										<Line type="linear" dataKey="avg" stroke={C.mint} strokeWidth={2} dot={false} />
									</LineChart>
								</ResponsiveContainer>
							</div>
						)}
					</section>
					<div style={{ ...panel, marginTop: 14 }}>
						<Heading>The end</Heading>
						<p style={{ fontSize: 14, color: C.muted, lineHeight: 1.5, margin: 0 }}>
							Built end to end on MotherDuck with public data. Raw files in, cleaned and matched, ranked and served in one place. If you want your own data tidied up like this, I am Johnny at Greyskull Analytics.
						</p>
						<p style={{ fontSize: 14, lineHeight: 1.5, margin: '12px 0 0' }}>
							<a href={REPO} target="_blank" rel="noopener noreferrer" style={{ color: C.mint, fontWeight: 700 }}>See the full end to end solution on GitHub →</a>
						</p>
					</div>
					{nav}
				</div>
			)}

			{/* Footer: data credits and last updated date. */}
			<footer style={{ display: 'flex', flexDirection: 'column', gap: 14, fontSize: 12, lineHeight: 1.7, color: C.muted, borderTop: `1px solid ${C.line}`, paddingTop: 20, marginTop: 28, paddingBottom: 8 }}>
				<span>Cuisine is inferred by matching Food Standards Agency records to Overture Maps categories, so a few places will be misfiled.</span>
				<span>Data: {SOURCES.map(([label, href], i) => (<span key={href}>{i > 0 ? ' · ' : ''}<a href={href} target="_blank" rel="noopener noreferrer" style={{ color: C.mint }}>{label}</a></span>))}</span>
				<span>Contains public sector information licensed under the <a href={OGL} target="_blank" rel="noopener noreferrer" style={{ color: C.mint }}>Open Government Licence v3.0</a>.</span>
				<div style={{ display: 'flex', flexWrap: 'wrap', gap: 16, justifyContent: 'space-between', alignItems: 'center', marginTop: 6 }}>
					<span>{updated ? `Data last updated ${String(updated)}` : ''}</span>
					<span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}><FooterLogo height={32} /> <span style={{ color: C.muted }}>on</span> <strong style={{ color: C.md }}>MotherDuck</strong> <span className="animate-bounce" style={{ display: 'inline-block', fontSize: 20 }}>🦆</span></span>
				</div>
			</footer>
			</div>
		</main>
	);
}
