from util.app_constants import ErrorMessages, ErrorNumbers


def getResponse(err_msg,
                err_no,
                data=None,
                result_count=0,
                lang_id=1):
    new_err_msg = getMessageByLang(err_msg=err_msg, err_no=err_no, lang_id=lang_id)
    if err_no == ErrorNumbers.field_required_error_no:
        new_err_msg = f"{new_err_msg} {err_msg}"

    result = {'ErrMsg': new_err_msg, 'ErrNo': err_no}
    # response = {'Result': result, 'Data': data}
    response = {'result_count': str(result_count), 'Result': result, 'Data': data}
    return response


def getMessageByLang(err_no, lang_id, err_msg):
    if lang_id == "1":
        attr_name = f"ar_{err_no}"
        return getattr(ErrorMessages, attr_name, err_msg)
    else:
        attr_name = f"en_{err_no}"
        return getattr(ErrorMessages, attr_name, err_msg)
