import requests
import dns.resolver

from urllib.parse import urlparse
from collections import defaultdict


# ==========================
# MCDN API
# ==========================

MCDN_API_KEY = "tDUFQSU24H6jszr4DW3ac8hln3P0YiCH3SZLbQYY7UecLDv58H"

MCDN_BASE_URL = (
    "https://openapi2.idcservices.net/api/v2"
)


# ==========================
# INPUT URL
# ==========================

INPUT_URLS = [

    "https://app-cdn.xckj.io/iapetus/android/1.002.61/n8.apk",
    "https://app-cdn.caijing365.net/iapetus/android/1.002.61/n8.apk",
    "https://app-cdn.dync.io/iapetus/android/1.002.61/n8.apk",
    "https://m.progxpred.com/iapetus/android/1.002.61/n8.apk",
    "https://m.progjectx.com/iapetus/android/1.002.61/n8.apk",
    "https://m.prog4tech.com/iapetus/android/1.002.61/n8.apk",
    "https://m.progxgir1.com/iapetus/android/1.002.61/n8.apk",
    "https://m.progx5tar.com/iapetus/android/1.002.61/n8.apk",
    "https://m.zhyrmx.com/iapetus/android/1.002.61/n8.apk",
    "https://m.lpylbx.com/iapetus/android/1.002.61/n8.apk",
    "https://m.zy88hao.com/iapetus/android/1.002.61/n8.apk",
    "https://srvapp.zcvew.com:9530/iapetus/android/1.002.61/n8.apk",
    "https://srvapp.zcvew.com:9630/iapetus/android/1.002.61/n8.apk",
    "https://m.zqlz3x.com/iapetus/android/1.002.61/n8.apk",
    "https://m.mhscjz.com/iapetus/android/1.002.61/n8.apk",
    "https://m.esenvip.com/iapetus/android/1.002.61/n8.apk",

]


# ==========================
# CDN Mapping
# ==========================

CNAME_MAPPING = {

    "MCDN": [
        ".cdn.idcservices.net"
    ],

    "SSCDN": [
        ".sspeeddns.com"
    ],

    "UDUN": [
        ".xmocloud01.com"
    ],

    "EdgeNext": [
        ".byteshieldcdn.com",
        ".byteshieldcdn.net",
        ".omutn.com",
        ".wzcqvu.com"
    ]

}


# ==========================
# Provider Rule
# ==========================

MCDN_PROVIDER_MAPPING = {

    "BaishanCloud": True,
    "BaishanCloud In-China": True,

    "CDNetworks": True,

    "Wangsu": True,
    "Wangsu Near-China": True,


    "CloudFront": False,
    "GMA": False,

    "CN2 Apollo": False,
    "CN2 Jupiter": False,
    "CN2 Poseidon": False

}



def get_domain(url):

    return urlparse(url).hostname



# ==========================
# Get CNAME
# ==========================

# ==========================
# Get CNAME
# ==========================

def get_cname(domain):

    try:
        result = dns.resolver.resolve(
            domain,
            "CNAME"
        )

        return str(result[0]).lower().rstrip(".")


    except dns.resolver.NXDOMAIN:

        return "NXDOMAIN"


    except Exception:

        return None



def detect_cdn(domain):

    cname = get_cname(domain)


    if cname == "NXDOMAIN":

        return "DNS_ERROR"


    if not cname:

        return "Unknown"



    for cdn, suffixes in CNAME_MAPPING.items():

        for suffix in suffixes:

            if cname.endswith(suffix):

                return cdn



    return "Unknown"


def get_platforms(domain):

    url = (
        f"{MCDN_BASE_URL}"
        f"/zones/{domain}/platforms/"
    )


    headers = {

        "apikey": MCDN_API_KEY.strip()

    }


    r = requests.get(
        url,
        headers=headers,
        timeout=10
    )


    data = r.json()


    if data.get("meta", {}).get("status") != "success":

        raise Exception(
            data.get(
                "message",
                "API Failed"
            )
        )


    return data



def check_mcdn(domain):

    data = get_platforms(domain)

    preload = []

    skipped = []


    for item in data.get("data", []):

        provider = item.get(
            "displayName"
        )

        status = item.get(
            "status"
        )

        enable = item.get(
            "enable"
        )


        support = MCDN_PROVIDER_MAPPING.get(
            provider
        )


        if support is None:

            skipped.append(
                {
                    "provider": provider,
                    "reason": "Unknown Provider"
                }
            )

            continue


        # Unsupported 優先

        if support is False:

            skipped.append(
                {
                    "provider": provider,
                    "reason": "Preload Unsupported"
                }
            )

            continue


        if enable is not True:

            skipped.append(
                {
                    "provider": provider,
                    "reason": "Disabled"
                }
            )

            continue


        if status != "completed":

            skipped.append(
                {
                    "provider": provider,
                    "reason": f"Status={status}"
                }
            )

            continue


        preload.append(provider)


    return preload, skipped
# ==========================
# Main
# ==========================

def main():

    preload_result = {}

    skipped_result = defaultdict(list)

    failed_result = []


    total_count = len(INPUT_URLS)

    success_url = set()

    skipped_url = set()

    failed_url = set()



    for url in INPUT_URLS:


        domain = get_domain(url)

        cdn = detect_cdn(domain)


        print(
            f"[INFO] {domain} => {cdn}"
        )



        # ==========================
        # Non MCDN
        # ==========================

        if cdn != "MCDN":


            skipped_url.add(url)


            skipped_result[url].append(
                f"{cdn} - NOT MCDN"
            )


            continue



        # ==========================
        # MCDN
        # ==========================

        try:

            providers, skipped = check_mcdn(domain)


        except Exception as e:


            failed_url.add(url)


            failed_result.append(
                {
                    "url": url,
                    "reason": str(e)
                }
            )


            continue



        # ==========================
        # Preload Success
        # ==========================

        if providers:


            success_url.add(url)


            for provider in providers:


                preload_result.setdefault(
                    provider,
                    []
                )


                preload_result[provider].append(
                    url
                )



        # ==========================
        # Skipped Provider
        # 只有完全沒有可預熱 CDN 才列入 Skipped
        # ==========================

        if not providers:

            skipped_url.add(url)

            if skipped:
                for item in skipped:
                    skipped_result[url].append(
                        f"{item['provider']} - {item['reason']}"
                    )
            else:
                skipped_result[url].append(
                    "No Preload CDN - No preloadable CDN"
                )



    # ==========================
    # Output
    # ==========================


    print()

    print(
        "================"
    )

    print(
        "MCDN Preload Request"
    )

    print(
        "================"
    )

    print()

    print(
        "Hi @mlycsts 請協助將以下路徑進行 preload，謝謝。"
    )

    print()

    print(
        "CDN provider :"
    )


    # ==========================
    # Preload List
    # ==========================

    if preload_result:


        for provider, urls in preload_result.items():


            print()

            print(
                provider
            )


            for url in urls:

                print(
                    url
                )


    else:


        print(
            "None"
        )



    # ==========================
    # Skipped
    # ==========================

    if skipped_result:


        print()

        print(
            "================"
        )


        print(
            "Skipped"
        )



        for url, reasons in skipped_result.items():


            print()

            print(
                f"URL: {url}"
            )


            print()


            reason_group = defaultdict(list)



            for reason in reasons:


                provider, status = reason.split(
                    " - ",
                    1
                )


                reason_group[status].append(
                    provider
                )



            print(
                "Reason:"
            )



            for status, providers in reason_group.items():


                print()

                print(
                    f" - {status}:"
                )


                print(
                    f"   {', '.join(providers)}"
                )



    # ==========================
    # Failed
    # ==========================

    if failed_result:


        print()

        print(
            "================"
        )


        print(
            "Failed"
        )



        for item in failed_result:


            print()

            print(
                f"URL: {item['url']}"
            )


            print(
                f"Reason: {item['reason']}"
            )



    # ==========================
    # Summary
    # ==========================

    print()

    print(
        "================"
    )


    print(
        "Summary"
    )


    print()


    print(
        f"Total URL   : {total_count}"
    )


    print(
        f"Success URL : {len(success_url)}"
    )


    print(
        f"Skipped URL : {len(skipped_url)}"
    )


    print(
        f"Failed URL  : {len(failed_url)}"
    )


    # ==========================
    # Customer Message
    # ==========================

    if success_url:

        print()

        print(
            "================"
        )

        print(
            "MCDN Preload Completed"
        )

        print(
            "================"
        )

        print()

        print(
            "Hi XXX all the url(s) have been successfully preloaded, "
            "CDN provider suggested that it is better to release "
            "the new ipa/apk version 1 hour after the pre-load "
            "for the CDN nodes to have sufficient time to heat up. "
            "Thank you."
        )


if __name__ == "__main__":

    main()