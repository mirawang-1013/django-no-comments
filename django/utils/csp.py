import secrets

from enum import StrEnum



from django.utils.functional import SimpleLazyObject, empty





class CSP(StrEnum):

    



                   

    HEADER_ENFORCE = "Content-Security-Policy"

    HEADER_REPORT_ONLY = "Content-Security-Policy-Report-Only"



                                    

    NONE = "'none'"

    REPORT_SAMPLE = "'report-sample'"

    SELF = "'self'"

    STRICT_DYNAMIC = "'strict-dynamic'"

    UNSAFE_EVAL = "'unsafe-eval'"

    UNSAFE_HASHES = "'unsafe-hashes'"

    UNSAFE_INLINE = "'unsafe-inline'"

    WASM_UNSAFE_EVAL = "'wasm-unsafe-eval'"



                                                               

                                                                         

            

    NONCE = "<CSP_NONCE_SENTINEL>"





class LazyNonce(SimpleLazyObject):

    



    def __init__(self):

        super().__init__(self._generate)



    def _generate(self):

        return secrets.token_urlsafe(16)



    def __bool__(self):

        return self._wrapped is not empty





def build_policy(config, nonce=None):

    policy = []



    for directive, values in config.items():

        if values in (None, False):

            continue



        if values is True:

            rendered_value = ""

        else:

            if isinstance(values, set):

                                                                            

                                                                         

                values = sorted(values)

            elif not isinstance(values, list | tuple):

                values = [values]



                                                                             

                                                                              

            if (has_sentinel := CSP.NONCE in values) and nonce:

                values = [f"'nonce-{nonce}'" if v == CSP.NONCE else v for v in values]

            elif has_sentinel:

                values = [v for v in values if v != CSP.NONCE]



            if not values:

                continue



            rendered_value = " ".join(values)



        policy.append(f"{directive} {rendered_value}".rstrip())



    return "; ".join(policy)

