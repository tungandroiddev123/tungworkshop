from openai import AzureOpenAI
import time
from tenacity import (
    retry,
    wait_random_exponential,
    stop_after_attempt,
    retry_if_exception_type,
)
from openai import RateLimitError, APIError
import os
import streamlit as st
import pandas as pd
import json

os.environ["AZURE_OPENAI_ENDPOINT"] = ""
os.environ["AZURE_OPENAI_API_KEY"] = ""
os.environ["AZURE_DEPLOYMENT_NAME"] = "GPT-4o-mini"

client = AzureOpenAI(
    api_version="2024-07-01-preview",
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
)

# Define functions
functions = [
    {
        "name": "generate_itinerary",
        "description": "Generate a highly detailed travel itinerary for a given destination and duration. Return a JSON object with comprehensive information. Provide detailed plans for each day including specific activities with precise times, exact locations with addresses and contact information, estimated costs in local currency, and specific transportation methods. Include options for different budget levels (economy, moderate, luxury). Provide detailed information about accommodation options with names, addresses, contact information, and price ranges. Include an overall budget breakdown with estimated costs for transportation, accommodation, activities, and food. Include alternative activities in case of bad weather or unexpected events.",
        "parameters": {
            "type": "object",
            "properties": {
                "destination": {
                    "type": "string",
                    "description": """
                        Make detailed schedule for Travel:""",
                },
                "days": {
                    "type": "integer",
                    "description": "Number of days to plan for",
                },
                "detail_travel": {
                    "type": "object",
                    "description": "Highly detailed travel information including specific transportation methods (e.g., train, bus, taxi) with schedules and costs, names and addresses of accommodations with contact information and price ranges, and specific activities with precise times and locations with addresses and contact information for each day. Include estimated costs for each activity and meal. Include alternative activities in case of bad weather or unexpected events.",
                    "properties": {},
                    "additionalProperties": {"type": "string"},
                },
            },
            "required": ["destination", "days"],
        },
    }
]


# Define function call api
@retry(
    retry=retry_if_exception_type((RateLimitError, APIError)),
    wait=wait_random_exponential(min=1, max=10),
    stop=stop_after_attempt(5),
    reraise=True,
)
def call_openai_function(prompt, destination, days):
    response = client.chat.completions.create(
        model=os.getenv("AZURE_DEPLOYMENT_NAME"),
        messages=[{"role": "user", "content": prompt}],
        functions=functions,
        function_call={
            "name": "generate_itinerary",
            "arguments": f'{{"destination": "{destination}", "days":{days}}}',
        },
    )
    return response


def plan_recommend(inputs):
    results = []
    for input_data in inputs:
        try:
            prompt = input_data["prompt"]
            destination = input_data["destination"]
            days = input_data["days"]
            res = call_openai_function(prompt, destination, days)
            results.append(res)
            time.sleep(1)
        except Exception as e:
            results.append(f"Lỗi với {destination}: {e}")
    return results


# --- STREAMLIT LAYOUT ---
st.title("Travel Plan")

tab1, tab2 = st.tabs(["Create Plan", "Plan recommend"])

with tab1:
    st.header("Tạo lịch trình cho chuyến đi của bạn")
    with st.form("itinerary_form"):
        destination = st.text_input("Điểm đến", "Paris")
        days = st.number_input("Số ngày", min_value=1, max_value=30, value=3)
        requirement = st.text_area("Yêu cầu", "budget: 1000000vnd, etc...")
        prompt = f"""
        Generate a detailed travel itinerary for {destination} for {days} days, considering the following requirements: {requirement}.

        The itinerary should be returned as a JSON object with the following structure:

        {{
            "destination": "{destination}",
            "days": {days},
            "itinerary": {{
                "Day 1": "Morning: Activity 1, Afternoon: Activity 2, Evening: Activity 3",
                "Day 2": "Morning: ..., Afternoon: ..., Evening: ...",
                ...
            }},
            "detail_travel": {{
                "Transportation": "...", 

                "Accommodation": "..." ,
                "DailyActivities": {{"Day 1": "...", "Day 2": "..."}}
        Return ONLY the JSON object.
        """
        submitted = st.form_submit_button("Tạo plan travel")

    if submitted:
        with st.spinner("Đang tạo Plan..."):
            try:
                # Gọi hàm OpenAI
                response = call_openai_function(prompt, destination, days)
                # Trích xuất arguments từ function_call
                arguments_str = response.choices[0].message.function_call.arguments
                try:
                    arguments = json.loads(arguments_str)
                    st.session_state.plan_arguments = arguments
                except Exception:
                    arguments = {}
                    st.session_state.plan_arguments = {}

                # Kiểm tra xem 'destination' có trong arguments không, nếu không thì sử dụng giá trị mặc định
                destination_name = arguments.get("destination", destination)

                # Hiển thị kết quả
                st.success(f"Lịch trình chi tiết cho {destination_name}:")

                # Kiểm tra xem có lịch trình chi tiết không và hiển thị
                if "itinerary" in arguments:
                    st.json(arguments["itinerary"])

                # Hiển thị lịch trình chi tiết (nếu có)
                # st.write("<pre>" + json.dumps(arguments, indent=4) + "</pre>", unsafe_allow_html=True)
                st.subheader("Thông tin chi tiết chuyến đi:")
                st.markdown(f"**Điểm đến:** {arguments.get('destination', 'Không có')}")
                st.markdown(f"**Số ngày:** {arguments.get('days', 'Không có')}")

                if "detail_travel" in arguments:
                    st.subheader("Chi tiết plan chuyến đi:")
                    detail_travel = arguments["detail_travel"]
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown("**Vận chuyển:**")
                        st.write(detail_travel.get("Transportation", "Không có"))

                    with col2:
                        st.markdown("**Chỗ ở:**")
                        st.write(detail_travel.get("Accommodation", "Không có"))
                    st.markdown("**Hoạt động theo ngày:**")
                    for day, activity in detail_travel.items():
                        if day not in ["Transportation", "Accommodation"]:
                            st.markdown(f"**{day}:** {activity}")
                else:
                    st.info("Không có thông tin chi tiết khác.")

            except Exception as e:
                st.error(f"Lỗi: {e}")

with tab2:
    st.header("Plan recommend")
    batch_inputs = [
        {"prompt": "Plan a travel itinerary.", "destination": "Paris", "days": 3},
        {"prompt": "Plan a travel itinerary.", "destination": "Tokyo", "days": 5},
        {"prompt": "Plan a travel itinerary.", "destination": "New York", "days": 4},
    ]
    if st.button("Get plan recommend"):
        with st.spinner("Đang get plan recommend..."):
            outputs = plan_recommend(batch_inputs)
            for idx, output in enumerate(outputs):
                destination = batch_inputs[idx]["destination"]
                # with st.expander(f"📍 {destination}", expanded=(idx == 0)):
                if hasattr(output, "model_dump"):
                    data = output.model_dump()
                    # Lấy arguments từ function_call
                    arguments_str = (
                        data.get("choices", [{}])[0]
                        .get("message", {})
                        .get("function_call", {})
                        .get("arguments", "{}")
                    )
                    try:
                        arguments = json.loads(arguments_str)
                    except Exception:
                        arguments = {}

                    # Hiển thị kết quả
                    st.subheader("Thông tin chi tiết chuyến đi:")
                    st.markdown(
                        f"**Điểm đến:** {arguments.get('destination', destination)}"
                    )
                    st.markdown(f"**Số ngày:** {arguments.get('days', 'Không có')}")

                    if "detail_travel" in arguments:
                        st.subheader("Chi tiết plan chuyến đi:")
                        detail_travel = arguments["detail_travel"]
                        col1, col2 = st.columns(2)
                        with col1:
                            st.markdown("**Vận chuyển:**")
                            st.write(detail_travel.get("Transportation", "Không có"))

                        with col2:
                            st.markdown("**Chỗ ở:**")
                            st.write(detail_travel.get("Accommodation", "Không có"))
                        st.markdown("**Hoạt động theo ngày:**")
                        for day, activity in detail_travel.items():
                            if day not in ["Transportation", "Accommodation"]:
                                st.markdown(f"**{day}:** {activity}")
                    else:
                        st.info("Không có thông tin chi tiết khác.")

                elif hasattr(output, "model_dump_json"):
                    st.code(output.model_dump_json(), language="json")
                else:
                    st.error(output)

with st.sidebar:
    with st.expander("Chat về chuyến đi"):
        if "messages" not in st.session_state:
            st.session_state.messages = []
        if "plan_arguments" not in st.session_state:
            st.session_state.plan_arguments = {}

        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        if prompt := st.chat_input("Bạn muốn hỏi gì về chuyến đi?"):
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            with st.spinner("Đang suy nghĩ..."):
                messages_for_api = []
                # Thêm tin nhắn hệ thống với thông tin plan nếu có
                if st.session_state.plan_arguments:
                    plan_context = json.dumps(
                        st.session_state.plan_arguments, indent=2, ensure_ascii=False
                    )
                    system_message = f"Bạn là một trợ lý du lịch. Đây là kế hoạch chi tiết cho chuyến đi. Hãy trả lời các câu hỏi của người dùng dựa trên kế hoạch này:\n\n```json\n{plan_context}\n```"
                    messages_for_api.append(
                        {"role": "system", "content": system_message}
                    )

                # Thêm lịch sử chat
                messages_for_api.extend(
                    [
                        {"role": m["role"], "content": m["content"]}
                        for m in st.session_state.messages
                    ]
                )
                # Gửi toàn bộ lịch sử trò chuyện đến API để có câu trả lời theo ngữ cảnh
                api_response = client.chat.completions.create(
                    model=os.getenv("AZURE_DEPLOYMENT_NAME"),
                    messages=messages_for_api,
                )
                response = api_response.choices[0].message.content
                st.markdown(response)
            # Thêm câu trả lời của trợ lý vào lịch sử trò chuyện
            st.session_state.messages.append({"role": "assistant", "content": response})
