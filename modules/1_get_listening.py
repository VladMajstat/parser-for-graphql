"""Парсер списку вакансій: бере результати пошуку SEEK і зберігає базові дані в БД."""

from load_django import *  # noqa: F401,F403  # Ініціалізація Django оточення.
from parser_app.models import JobListing, Category  # Моделі для збереження вакансій і категорій.
import copy  # Глибоке копіювання словників параметрів.
import os
import time  # Затримки між запитами.
from pprint import pprint  # Зручний друк статистики.
import requests  # HTTP-запити до API SEEK.

BASE_URL = "https://www.seek.com.au/api/jobsearch/v5/search"  # Public endpoint пошуку вакансій.

PARAMS = {  # Базові параметри запиту пошуку.
    "siteKey": "AU-Main",
    "sourcesystem": "houston",
    "eventCaptureSessionId": "4809f078-6662-4c9c-82e5-89b5ba3bcde4",
    "userid": "4809f078-6662-4c9c-82e5-89b5ba3bcde4",
    "userqueryid": "28450e5a59dec66933e62eefd37c8d5b-1144842",
    "usersessionid": "4809f078-6662-4c9c-82e5-89b5ba3bcde4",
    "page": "1",
    "classification": "1220",
    "source": "FE_HOME",
    "pageSize": "22",
    "include": "seodata,gptTargeting,relatedsearches",
    "locale": "en-AU",
    "seekerId": "593321328",
    "solId": "f6ea8a0c-e388-47f9-9ff9-c2bd4f3ffc6a",
    "relatedSearchesCount": "12",
    "queryHints": "spellingCorrection",
}

COOKIES = os.getenv("SEEK_COOKIES", "")  # Cookie-рядок для запитів.

HEADERS = {  # Заголовки HTTP для запитів.
    "accept": "application/json, text/plain, */*",
    "accept-encoding": "gzip, deflate, br, zstd",
    "accept-language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7,uk;q=0.6",
    "priority": "u=1, i",
    "referer": "https://www.seek.com.au/jobs-in-real-estate-property?source=FE_HOME",
    "sec-ch-ua": "\"Not(A:Brand\";v=\"8\", \"Chromium\";v=\"144\", \"Google Chrome\";v=\"144\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"Windows\"",
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin",
    "seek-request-brand": "seek",
    "seek-request-country": "AU",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36",
    "x-seek-checksum": "12d30343",
    "x-seek-site": "Chalice",
    "host": "www.seek.com.au",
    "cookie": 'sol_id=f6ea8a0c-e388-47f9-9ff9-c2bd4f3ffc6a; ajs_anonymous_id=dacf5f548eee54cc99574178cd958665; _ga=GA1.1.119753690.1771396561; _gcl_au=1.1.1261197262.1771396561; _pin_unauth=dWlkPU5EQTRZakkzTXpJdFpqUXhaUzAwTlRSbUxXRTNNMk10WVdWbE5EQmtOVGsxWWpNMg; _hjSessionUser_162402=eyJpZCI6ImI1NTM4YWEzLTIwYzItNTc3ZC1hNGVjLTEzOGQyY2E4MDJmMSIsImNyZWF0ZWQiOjE3NzEzOTY1NjEzMTEsImV4aXN0aW5nIjp0cnVlfQ==; g_state={"i_l":0,"i_ll":1771396574795,"i_e":{"enable_itp_optimization":0}}; last-known-sol-user-id=cb28de025b183b51885bd3c745a5be0c51c236a303391b57a416b0b9e8fef78bbb9a222d5c84d1b7fcd0a7cdc1be60c188bcf55f5ad5f959e4d4a586b1dfdbbe823f8f88ed453c552fbf77b48fd2396d36572e9aa2aa4ae4b4d3fb6f7b65dc5e3e8329f836e5062ea7721ddee1b8e8cc7c8f01f6d75d66bc8d506e3f2437bb40dcff2d2f2cc1f0f7f565bd92a56e24876ceba70d0cb6ace6bb824d63cc95a2b437bab54ae23a8e58f85ca0baa16af07a996dd73bcf18; registeredCandidateId=593321328; da_csq_profile=%7B%22jobViewEventsCompressed%22%3A%220-2%7C2-32%22%2C%22jobApplyEventsCompressed%22%3A%22%22%2C%22lastUpdateDate%22%3A%222026-02-20T15%3A27%3A51.499Z%22%2C%22jobViewCount_30d%22%3A34%2C%22jobApplyCount_30d%22%3A0%2C%22dateLastProfileUpdate%22%3A%222026-02-18T06%3A40%3A14.156Z%22%2C%22daysSinceLastProfileUpdate%22%3A0%7D; _cfuvid=9JEoX1.mSZv1axRbnzUejZctFDGVNw_kJsBOMiXA0UU-1771737097839-0.0.1.1-604800000; _hjHasCachedUserAttributes=true; _clck=1vjrmx7%5E2%5Eg3s%5E0%5E2240; _legacy_auth0.yGBVge66K5NJpSN5u71fU90VcTlEASNu.is.authenticated=true; auth0.yGBVge66K5NJpSN5u71fU90VcTlEASNu.is.authenticated=true; da_searchTerm=undefined; __cf_bm=WyZrNb6aBhUJLAvMiDfg2brf2dVEoshlkh4dyu7LwUI-1771748849-1.0.1.1-WeSLkYtS.Ubrb8CPzCSrSxXGm5jowM64RedIna9zCS67oO4F6toRebSZK1x1tcKizkSgfE2yGsV._tOPEskNRxIClcj65JMch9r1k6IZugE; _hjSession_162402=eyJpZCI6ImNhZmZlOTk0LWYxZWEtNDg4ZS05ZjI2LTZkN2RmMWNiMzczZSIsImMiOjE3NzE3NDg4NjAwNzUsInMiOjAsInIiOjAsInNiIjowLCJzciI6MCwic2UiOjAsImZzIjowLCJzcCI6MH0=; da_anz_candi_sid=1771748863603; da_cdt=visid_019c6f76764100360a31e95ef0cc0506f0018067009d8-sesid_1771748863603-hbvid_f6ea8a0c_e388_47f9_9ff9_c2bd4f3ffc6a-tempAcqSessionId_1771748863404-tempAcqVisitorId_f6ea8a0ce38847f99ff9c2bd4f3ffc6a; appSession.0=eyJhbGciOiJkaXIiLCJlbmMiOiJBMjU2R0NNIiwiaWF0IjoxNzcxMzk2NjAwLCJ1YXQiOjE3NzE3NDkxMTksImV4cCI6MTc3OTUyNTExOX0..hauee9v1u06Q7AIS.6XgTsejNaAta3d74wYVwr4Z1UO__z9fCM61bVn_A-oYTTyQmnd-gz9DQz2HL9Hjh0_oakhXzbbwIZBdT5x5EEnY0VxIuVZnSB1RHG6ggm24sAEFAQBfzEmpAsLREcQsAjbAn1RMvzGJNsjg4iSJL0lHXld3_jmhY4Zzjc-sEUprpcr4QQQSY47kdbKxFtH2MnjWb9TUsZkYLPNLVWAZEiVtwgtc9x66JmTkokQcD6g8fTvGP_UxRjPDZ8TM5fsaLuV4czW7u_QWyvw3khxyuNgDxei_bTjLSCRnQ0bNiqLGtmlFpp7AUAYEYUquSBU4oWSK0cofiQcA7bHs5VMjMB5Xid2wfWtJKQyx7gMc3oT_ruT7ZySpNdLY6mNaW8723RHOCTkHoRGqC2S0Qkb1cM-ADv0VPzdata-khSNAzK3r8FaajUXL4RFVOTl1EeRONzso0GLmvLICGLkuVYV-sj2M606fIlUUvvEw8QCtpXZaleEgp82004WgtoJL_lVHlR3YaAeZL7jVW0MvgeII01Tllk2Oem0KJSJKNCjmczeUSk6qpXwlqbrMucWDT_VEHt0tV-9EyceRDQ08av0GLeiT25GAdrsQoadytIkATh7jUHr2jp7YFZBaj8H1pEDvOg-f9YAoATixsfpm3pnlu8CbmsTCPyEl9JSSuaMvq1s17VsSvROTyeQ2ftmuAHZgwpvKQLqs8W0Uf90OVmhITZQUV-Wa7zWy-P1haPY2FiqthbGO2EXYnYYxkRmFps7WxKSsqsMhK8A5A5IY7xqeDC04eNcey2bWUzsKwnfvKMeYXzD9c31a71Ykz8J-gQvO4mBol3zH7Yzb8uFYtoYioAA2DJPhnQEcQ_Nc7jtxL_5z0lyLF4fGcNX3_u7Jv6LqVieSPyJ4wPf17L7CBgPYPzQqFQTvC3pT1l86VhuHiN8Xh0swGDREb5SgpfgSsWE9OnCZPFcuOaszbFjJwOrwN-tIskNI4WUP4EPJB9DiYJeOqVXwC-U91QsXyrQ6ngDGJcr3ot7bCAFvS7mN9OsaKRFjuNVXvReKkxoT43OXwIRiJDw7e5_9s8-_rsIwLgL2sFV70Hr-p7BO910YJ6nulfK-e2sDAkODvb0Aaz0gg11FKwh1ZCqI_ITZ4JrtbFvHUqKGj5vrzwfQPca3Z4nOhofuJKf125-nkCU1KkdMJTsi5qeiP66je-Lgh_8tIqtsODq4D8kwvnleX3Wr8bKdsiiNJ31gKIFaL-d0lifid0dhGXYtH4O5Iv3kAtCuSger9gtUm1cxglnLaNzwK-6LqmUNmDjln-DpMQAfHr8bu00WL6IbK5fQBe1X4KJ0VEAkbFxQW4gipuCuLHejWbi_XAhN5zeJ0z8TuCVZ4JTKxIrcAoJIoetOfN6jttYOx6cIsFm7UCClFmfh0RJmNMhgKCq2_Jx84cRTIjatDPEL9AxksToq3lttytgzU2sDAL6rIyNRMshVIeNgTez-xsRce1gEuWTNxKrLDjvT8qhgZcAgcP77Ul7nvznWzSoL_R6k2-3e8Qt4eRN7NNTNbUwZv53zRvlPsVIdoJnpKIzLrYoEy-7uYzfF0xyeiOfEZ5-kBuIbXnanzrRUihJZWlHf7jNrCP_gNdabRA22AwV9hntaZkMssyuDWsCpnXCiDqGT4cZoJEe4Rzh_YJiuBTiaDICQZDt4XieD52K6-aZKJaa1uolg3_XIrmlDcFbGHBYD3o2ZsNPl96spBbm-KXrdvL7QD75qLxPxiPWYrE4qICHY4E0lUOHFp6tj8HysKTHYaNIkdGl6FOjWTwwp9r_bN9BFffcLKzb8IYjnJ1goJ7_6UDsdGgUK-hcgZDToR21CoJlb9I-qtTf-2WXvIIbxoZrhiOT9NvqhijNfBZ7emYa284axxcDUpINX06afPVb1e8dj3NG-CLn81QSUtjPIcyxTRZhf5f44-6sgx8js7NVwNlnp5Cax6iBj83EdaNDw_HvtuyTRbK8qYE2KjRmNRumT18sblnjEl0K_67c7m7AzvcIB8UkdUBA8F2GUFsBUnQTKfONBJT5iekb6lraQVh5v8jtOsTHmuXVnaXVYsQUcUbdxRo3MyxqAMjgBqoPZo_F81uVJLSYsLx6uFz2OwphEQZrIGvp73tIT8vWNbPdJLSIF5qppjMQ-gCn0B6MCwcpB5Bvn9d-AQsuEu5aryf-V5JK6qry8x4VfX-DFncwFpawYgIlZw-F2V7ihB8mF9yKL-bZzpP0EC5M7pCjC2h8JhuO1dl_nl7PZjdeXKZ2JjuUYASHjO_B0hBHVevMfRN6atTXek5IE4RjgmO0bv6wKNRPZefaXhsADAUv5Uw2NnYEYupoVd1kmvYJ6yq8aY9zHHOP6z0NBWcATuWQgqHy3TsMFBlAKDSU3E7DwiUPiT4daPLTH3H3W7psl_jH45ma3IwMyZXvG3k4b46gWohLmMlibmN7nNNukfWz3xnJxtCLnICMsJz-8J089d6UsrcjFFNer4TkbbZzcunqf4Zq7eHYJ0nxARNpfpKFMqJdJqZdcQ9Hc-b-sJTp-b0SAfcU-bw-YNfbK5isyASrbLPBXpUVkAuTyzESal8B8ROJ7eKmrQdQQhZVKSLwpkeZL3IN-48ihKVg4eWMLwRNwx7hpcBS4x-5pY1ErCZYcwVShCvDQ94vlesfHeoLjnQ2pzLO8xToCoMRvyTT_YEMFqR7HD0joBQ2WQ_t9oRynxvsR2aaqy5fdl2VXQEJ4tob7ncEl0VYrG4WDU81jE79ynlf76Hf71xR0_UDgKmLpJF-O2CJeVKZ1Nml1Q-Q0xP5QWQAl5QTSxXjdffXIIPG7URIxg6OcwGX_vapb0faglpZ9fXjCPNiUPw1yWlQjTjOhuADhiYWc1JlACmJWocV1Urf_bNFMceY_pFZm3S8XuM_qiuWCuYOW2ae09ze2jKTWnydBR-gD9KO5bETAyUvhJ9wIBNg1JvLUcbRE4Ehq-lfM_plaHBx8l59JLvWwl6vXBJXLsCZ14gk_Y9HCoM-qadMw_tAytYrJsFhz5FV7_jm1injr7Wq9VqfQYF_71xit5xHGxrhfaFA0Mo1NTWzyRhY6VB1a9YCkmopYny_iBwXPjsIebjwrRuJmkPCy7ZttzxkuE70B_K501bsjerohNoqFspP03aplMJVeKScOm7CQ4ITiDW01IbiXAPbfeMuVenBQD8vk2W8cqEl02xV9JKcCN4d9928sffNW16yUnwZEqTxF11g6Pybwbrbrj8yaBEU0XD7ZoNNaEKqiFOdg98DaR25wfgBdfvMDLYIqqZKfdU2VEzHcX3aBeNxl5O25BpGK4RqUbO_x9pMwtgEICwuBHsG3XHbLiz3djuJGKyC_5qHHW5D854vDuDWZC-Tu2y49CDW8oTcJt2ZkSsxdnoaZfCAw2KyxC7NtvrRtvSmjPF2KNfnLAs4AjTE82noZYxYDUseCORwKhDv7GHVU1t4-2teGQnf5qmeWtR6lRk0SoVIIb1j__xokhK43I6jZTyY_5Oj3iW1MOoRSvx-earxCO0EhdiXkGuWH6FDdfjrHk6aV08R8JbtikgH404EkoMWp-UhokiWZ_PJTbAzUOZcx6ZgzjQ1d40up81utmqf0GgiRFq-kLcFtHOUk_ITWWUjaFZxmh5NSttDQZHEb7MciWYY2TcjlvRzLFn54jZq2CwO9PHPVZOaGhtuuraAmfQPrHK592-EVq0U8KIYgLDHtwCqxWWwgaXjfG7ldFpSEFIPg8TMOCIn3ThEidSnQsOKEL-LazD1OISLPfYAlVtvQrcDJdrrbAA78Umt9hymvm0cWImPxiLNfQ25OEvPwhWsecByf8fm_WH0hRaj14nhrJvo94Sx3lHqlIhc; appSession.1=LlR7KXgDgyVPBESU6m21sRUei6rtbnOhTDy8cJkVjtMOyGrinOUB2C0-Y2qZuVXurnav6UjY4AMrO67oGbcSWg5729egAHYdr05xBQI4Ssv8Y0GXsOeaK4vJ_HOmKCy30I0d747-e45GK5K3fmpEduHU_8i3JaOpdKS_xpVDwXQEkDKZLMwdstYFWoqC9loYhXHv6fbD-8dD3pzkB4uMwATTEL00K2YrN-0OjICROsjSUH3msPUcpeK03RoqocgETczVGo9cKc5l-k26zr5ut2sLPZfvicJEaWnf0asOWESXOpqoNF8oD52YqVTD3kOpYOJxPtuM8tG4ctE3bvkBlfa0wecihyK63KI10XPBQ65-oDUoFVUYkYxXL8HvMLzc2t5XEpRsn9lF2lrRe5B2e0lgiIJSlfJMUuWRO9q-F1eLbLJRJpETB564a3RZC1A9QY0eq3X1e4QTo9TWWSvnapUD1RjRZypjETtpDgSxxRm6pbyZSPpyOUwYcUEUPKfYL9CIP0G73NoAmYg2S9cr4vkMyFT6GmxXQm7zb8d9OQ_emetoIuQDfLbIAjH3dozvvDrkS7SbHJbTRunDp7TZ6cJ_QuzzyuCcl0yRE0LWBDKd4S-cf16RUH74WdKAyFAX1YlZTloK-B9KH0M2-ISJQy_CqydQVKqSS2DFrLvHMV8A8hZbbcmKg2yKS49UpsZr8tqa1ME4gijONElCgiag5Rhwlcf_VM2KlualVU_GeJj4TDU6VzyPUjOw8baul-fF87ZTk_Aqmya0lb02gKdcfN4HOPsdqDb-7Les1scsrGgADBLDLXxWLJ-s_nPXHx6_HjlmEcAlFyVQ_jPagMZPHOo0mdu16YbLM1JJrTtGdtJTRc8NEDqcnX-HY7yMYX1hTSHGC7tAHtSGR12Ykm9mSD2LoqIYu7Xg6LVQYpWvGA4wQv4tKwoQuSx21-yyZgBtuwpBq5ElcAlFWkWL0FWsKxLG5cQZ__NOpAhkY7Mrlr45gMjUHURg_KQInOQ9zOSiS0Wf9P_tzK8y_8WkTk6C5CRsj1bUtsutU3sH4Cm9JBBz18_HFXeotD8-68OdEld3lFbZD2IMa1MBFonKKMdANVp6kzWaw7RGd8CzxRfrVQyI_ePEabDcOnnxVqpvYA85-CoT_MdteqGqnGKgjkWnuskuRCoUk3pwiPB77llldLKThWp5V0xSRDZ3pxxYmfRtpBnESb1MDxjHGDprmhAwDnPiySBrbyRmD1kRCKgn5vMx0-mQIRU7Z4wHPRtc4JrVQNezIn5iqQPY98j655ir7ZmNjXUujoRU8z1PhNpmmf7tyYStivkUqu2Q68YRsiU4QPgt-1YlJVbMmL9MKmqxlT3Pju9iBgBJgJe3PSg4y6fAhyVdp6jG_cugvGvcb1GRiFI2J8nZD0XB1aUdQwle3XgBZujoPn5SFDsIIniN4ukBpvHbOAytR9nDbFoiGCavxEAJ-KrCeSicJIhWdkkDN6ajb9YkIJPtUtkQjtn7RzoVf1S5J99_6qixKWGuzxlrKf4NsBZCk9X6Je_z_508UsOGmRiNcLWdaviGLf5zFuZ-gB4F6hD7TvhEBrzdxss10JIaaX7o6OZDB6aRcFnV3eOVsKXW7HdyIEz9EZOW-NQYnfZtAdFD9oLDG4VFGZIx7sDnU8_Lc-jYp6Wwynb89t7hbqnMlVdg7TH2V4qskHQ4tCnc-4UQLT0ghwy5f2vE0qg1bMMdxOkDHZIaK5UjiWNpghje_Sn0KN2PPvNQ.-R8raE30_pSNpvbY0YA2KQ; __rtbh.lid=%7B%22eventType%22%3A%22lid%22%2C%22id%22%3A%22ctq4ZcWX9uZfBwEiPUdR%22%2C%22expiryDate%22%3A%222027-02-22T08%3A32%3A02.655Z%22%7D; _clsk=4sexrf%5E1771749352368%5E18%5E0%5Ey.clarity.ms%2Fcollect; main=V%7C2~P%7Cjobsearch~I%7C6246~OSF%7Cquick&set=1771749353136/V%7C2~P%7Cjobsearch~I%7C6261~OSF%7Cquick&set=1771749320570/V%7C2~P%7Cjobsearch~I%7C1223~OSF%7Cquick&set=1771749292894; _ga_JYC9JXRYWC=GS2.1.s1771748863$o10$g1$t1771749353$j27$l0$h0; __rtbh.uid=%7B%22eventType%22%3A%22uid%22%2C%22id%22%3A%22593321328%22%2C%22expiryDate%22%3A%222027-02-22T08%3A35%3A53.399Z%22%7D; JobseekerSessionId=0c64c4a3-1350-496c-963e-63a5662d6028; JobseekerVisitorId=0c64c4a3-1350-496c-963e-63a5662d6028; hubble_temp_acq_session=id%3A1771748863404_end%3A1771751183747_sent%3A38; utag_main=v_id:019c6f76764100360a31e95ef0cc0506f0018067009d8$_sn:8$_se:38%3Bexp-session$_ss:0%3Bexp-session$_st:1771751184276%3Bexp-session$ses_id:1771748863603%3Bexp-session$_pn:3%3Bexp-session$dc_visit:4$dc_event:1%3Bexp-session$dc_region:eu-central-1%3Bexp-session$_prevpage:search%20results%3Bexp-1771752984289; _uetsid=f95238900fac11f199b9d55e66f60461; _uetvid=175afce00c9411f1bdf8c32b7a4c30ee; _dd_s=rum=0&expire=1771750287831&logs=0'
,  # Cookies додаються до заголовків.
}


def get_listings(
    page: int = 1,
    classification_id: str | None = None,
    timeout: int = 30,
    delay_seconds: float = 0.0,
) -> dict:
    """Отримати JSON зі списком вакансій для сторінки page."""
    if delay_seconds:
        time.sleep(delay_seconds)  # Пауза між запитами.
    params = copy.deepcopy(PARAMS)  # Копія параметрів, щоб не псувати базові.
    params["page"] = str(page)  # Номер сторінки пошуку.
    if classification_id:
        params["classification"] = str(classification_id)
    response = requests.get(
        BASE_URL,
        params=params,
        headers=HEADERS,
        timeout=timeout,
    )  # Запит до API.
    response.raise_for_status()  # Кидає помилку при non-2xx.
    return response.json()  # Повертаємо JSON-відповідь.


def save_listings_to_db(
    pages: int = 20,
    delay_seconds: float = 0.2,
    classification_id: str | None = None,
) -> None:
    """Завантажити кілька сторінок і зберегти вакансії у БД."""
    total_created = 0
    total_skipped = 0
    total_items = 0
    for page in range(1, pages + 1):
        data = get_listings(
            page=page,
            classification_id=classification_id,
            delay_seconds=delay_seconds,
        )
        items = data.get("data", [])
        total_items += len(items)
        created = 0
        skipped = 0
        for item in items:
            try:
                job_id = item.get("id")
            except (AttributeError, KeyError, TypeError):
                job_id = None

            try:
                title = item.get("title")
            except (AttributeError, KeyError, TypeError):
                title = None

            if not job_id or not title:
                skipped += 1
                continue

            try:
                employer = item.get("employer") or {}
            except (AttributeError, KeyError, TypeError):
                employer = {}

            try:
                advertiser = item.get("advertiser") or {}
            except (AttributeError, KeyError, TypeError):
                advertiser = {}

            try:
                company_name = item.get("companyName")
            except (AttributeError, KeyError, TypeError):
                company_name = None

            if not company_name:
                try:
                    company_name = employer.get("name")
                except (AttributeError, KeyError, TypeError):
                    company_name = None

            if not company_name:
                try:
                    company_name = advertiser.get("description")
                except (AttributeError, KeyError, TypeError):
                    company_name = None

            try:
                company_id = employer.get("companyId")
            except (AttributeError, KeyError, TypeError):
                company_id = None

            if not company_id:
                try:
                    company_id = advertiser.get("id")
                except (AttributeError, KeyError, TypeError):
                    company_id = None

            try:
                url = f"https://www.seek.com.au/job/{job_id}"
            except (AttributeError, KeyError, TypeError):
                url = None

            data = {
                "job_id": job_id,
                "title": title,
                "company_name": company_name,
                "company_id": company_id,
                "url": url,
            }

            _, was_created = JobListing.objects.update_or_create(
                job_id=job_id,
                defaults=data,
            )
            if was_created:
                created += 1

        total_created += created
        total_skipped += skipped
        pprint({"created": created, "skipped": skipped, "page": page, "items": len(items)})

    pprint(
        {
            "created": total_created,
            "skipped": total_skipped,
            "pages": pages,
            "items": total_items,
            "classification": classification_id,
        }
    )


def save_listings_all_pages(
    delay_seconds: float = 0.2,
    classification_id: str | None = None,
    max_pages: int | None = None,
) -> None:
    """Пройти всі сторінки категорії та зберегти вакансії у БД."""
    page = 1
    total_created = 0
    total_skipped = 0
    total_items = 0
    page_size = int(PARAMS.get("pageSize", "22"))
    while True:
        if max_pages is not None and page > max_pages:
            break
        data = get_listings(
            page=page,
            classification_id=classification_id,
            delay_seconds=delay_seconds,
        )
        items = data.get("data", [])
        if not items:
            break
        total_items += len(items)
        created = 0
        skipped = 0
        for item in items:
            try:
                job_id = item.get("id")
            except (AttributeError, KeyError, TypeError):
                job_id = None

            try:
                title = item.get("title")
            except (AttributeError, KeyError, TypeError):
                title = None

            if not job_id or not title:
                skipped += 1
                continue

            try:
                employer = item.get("employer") or {}
            except (AttributeError, KeyError, TypeError):
                employer = {}

            try:
                advertiser = item.get("advertiser") or {}
            except (AttributeError, KeyError, TypeError):
                advertiser = {}

            try:
                company_name = item.get("companyName")
            except (AttributeError, KeyError, TypeError):
                company_name = None

            if not company_name:
                try:
                    company_name = employer.get("name")
                except (AttributeError, KeyError, TypeError):
                    company_name = None

            if not company_name:
                try:
                    company_name = advertiser.get("description")
                except (AttributeError, KeyError, TypeError):
                    company_name = None

            try:
                company_id = employer.get("companyId")
            except (AttributeError, KeyError, TypeError):
                company_id = None

            if not company_id:
                try:
                    company_id = advertiser.get("id")
                except (AttributeError, KeyError, TypeError):
                    company_id = None

            try:
                url = f"https://www.seek.com.au/job/{job_id}"
            except (AttributeError, KeyError, TypeError):
                url = None

            data = {
                "job_id": job_id,
                "title": title,
                "company_name": company_name,
                "company_id": company_id,
                "url": url,
            }

            _, was_created = JobListing.objects.update_or_create(
                job_id=job_id,
                defaults=data,
            )
            if was_created:
                created += 1

        total_created += created
        total_skipped += skipped
        pprint({"created": created, "skipped": skipped, "page": page, "items": len(items)})
        if len(items) < page_size:
            break
        page += 1

    pprint(
        {
            "created": total_created,
            "skipped": total_skipped,
            "pages": page if total_items else 0,
            "items": total_items,
            "classification": classification_id,
        }
    )


def run_for_categories(delay_seconds: float = 1.0, max_pages: int | None = None) -> None:
    """Запустити парсинг для всіх категорій з БД."""
    categories = Category.objects.all().order_by("id")
    if not categories:
        pprint({"error": "no_categories"})
        return
    for category in categories:
        save_listings_all_pages(
            delay_seconds=delay_seconds,
            classification_id=category.classification_id,
            max_pages=max_pages,
        )


if __name__ == "__main__":
    run_for_categories(delay_seconds=1.0, max_pages=None)
