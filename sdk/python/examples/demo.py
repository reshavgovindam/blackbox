from blackbox_sdk import BlackBox

with BlackBox(agent_id="sdk-demo-agent") as client:

    with client.execution(
        "document_research",
        metadata={"source": "sdk_demo"},
    ) as run:

        print("Execution ID:", run.execution_id)

        run.record(
            event_type="model_request",
            action="analyze_query",
            status="pending",
            model_name="qwen3:4b",
        )

        run.record(
            event_type="model_response",
            action="generate_research_plan",
            status="success",
            model_name="qwen3:4b",
            metadata={"synthetic": True},
        )

        run.record(
            event_type="tool_request",
            action="read_document",
            status="pending",
        )

        run.record(
            event_type="tool_result",
            action="read_document",
            status="success",
            metadata={"documents_read": 3},
        )

    timeline = client.get_timeline(run.execution_id)

    print("\n===== SDK EXECUTION TIMELINE =====")

    for event in timeline["events"]:
        print(
            event["event_type"],
            "|",
            event["status"],
            "|",
            event["action"],
        )

    assert timeline["count"] == 6

    assert timeline["events"][0]["event_type"] == (
        "execution_started"
    )

    assert timeline["events"][-1]["event_type"] == (
        "execution_completed"
    )

    event_id = timeline["events"][2]["event_id"]
    retrieved = client.get_event(event_id)

    assert retrieved["event_id"] == event_id

    print("\n===== FAILURE RECORDING TEST =====")

    try:
        with client.execution("failure_test") as failed_run:
            raise ValueError("Synthetic application failure")

    except ValueError:
        print("Original application exception preserved")

    failed_timeline = client.get_timeline(
        failed_run.execution_id
    )

    assert failed_timeline["count"] == 2

    assert failed_timeline["events"][-1]["event_type"] == (
        "execution_failed"
    )

    assert failed_timeline["events"][-1]["metadata"][
        "error_type"
    ] == "ValueError"

    print("Automatic failure recording: PASSED")
    print("Automatic lifecycle recording: PASSED")
    print("Timeline retrieval: PASSED")
    print("Individual event retrieval: PASSED")

print("\nBLACKBOX PYTHON SDK SUCCESSFUL")
