import streamlit as st
import mysql.connector
import os
from ai_services import (
    explain_topic,
    generate_mock_questions,
    evaluate_interview_answers,
    free_learn
)
def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
######################################################
st.set_page_config(page_title="GenAI Training Platform")
st.title("GenAI Training Institute Platform")
#################################################

# Initialize session state
if "user" not in st.session_state:
    st.session_state.user = None


# 3 ---------------- LOGIN ----------------
if st.session_state.user is None:
    auth_mode = st.radio("Choose Action", ["Login", "Student Signup"])
    if auth_mode == "Login":
        st.subheader("Login")
    email = st.text_input("Email", key="login_email")
    password = st.text_input("Password", type="password", key="login_password")

    if st.button("Login"):
        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                "SELECT user_id, name, role FROM users WHERE email=%s AND password=%s",
                (email, password)
            )
            user = cursor.fetchone()

            cursor.close()
            conn.close()

            if user:
                st.session_state.user = user
                st.success("Login successful")
                st.rerun()
            else:
                st.error("Invalid email or password")

        except Exception as e:
            st.error(f"Login failed: {e}")
    elif auth_mode == "Student Signup":
        st.subheader("Student Signup")

        name = st.text_input("Full Name", key="signup_name")
        email = st.text_input("Email", key="signup_email")
        password = st.text_input("Password", type="password", key="signup_password")

        if st.button("Create Account"):
            if not name or not email or not password:
                st.warning("All fields are required.")
            else:
                try:
                    conn = get_db_connection()
                    cursor = conn.cursor()

                    cursor.execute(
                        "SELECT user_id FROM users WHERE email=%s",
                        (email,)
                    )
                    if cursor.fetchone():
                        st.error("Email already registered.")
                    else:
                        cursor.execute(
                            """
                            INSERT INTO users (name, email, password, role)
                            VALUES (%s, %s, %s, 'student')
                            """,
                            (name, email, password)
                        )
                        conn.commit()
                        st.success("Account created. Please login.")

                    cursor.close()
                    conn.close()

                except Exception as e:
                    st.error(f"Signup failed: {e}")


# ---------------- ROLE ROUTING ----------------
else:
    role = st.session_state.user["role"]

    if role == "student":

        st.header("🎓 Student Page")

        student_id = st.session_state.user["user_id"]

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Check today's attendance
        cursor.execute(
            """
            SELECT * FROM attendance
            WHERE student_id = %s AND attendance_date = CURDATE()
            """,
            (student_id,)
        )
        attendance = cursor.fetchone()

        # If no attendance, mark ENTRY
        if attendance is None:
            cursor.execute(
                """
                INSERT INTO attendance (student_id, attendance_date, entry_time)
                VALUES (%s, CURDATE(), NOW())
                """,
                (student_id,)
            )
            conn.commit()
            st.success("Attendance entry marked")

            cursor.execute(
                """
                SELECT * FROM attendance
                WHERE student_id = %s AND attendance_date = CURDATE()
                """,
                (student_id,)
            )
            attendance = cursor.fetchone()

        # Show attendance info
        st.write("### Today's Attendance")
        st.write(f"Entry Time: {attendance['entry_time']}")

        if attendance["exit_time"] is None:
            if st.button("Exit / Check-Out"):
                cursor.execute(
                    """
                    UPDATE attendance
                    SET exit_time = NOW(), status = 'checked_out'
                    WHERE attendance_id = %s
                    """,
                    (attendance["attendance_id"],)
                )
                conn.commit()
                st.success("Exit time recorded")
                st.rerun()
        else:
            st.write(f"Exit Time: {attendance['exit_time']}")

        # Check if motivation already shown today
        cursor.execute(
            """
            SELECT COUNT(*) AS completed_count
            FROM student_topic_progress
            WHERE student_id = %s AND status = 'completed'
            """,
            (student_id,)
        )
        completed_count = cursor.fetchone()["completed_count"]

        cursor.execute(
            """
            SELECT COUNT(*) AS total_topics
            FROM topics
            """
        )
        total_topics = cursor.fetchone()["total_topics"]

        if completed_count == 0:
            st.info("Start your learning today. Completing the first topic unlocks your path.")
        elif completed_count < total_topics:
            st.info("Good progress! Complete the next topic to move forward.")
        else:
            st.success("Excellent work! You’ve completed all topics in this course.")

# learning path ####################
        st.header("📚 Learning Path")

        cursor.execute(
            """
            SELECT t.topic_id, t.topic_name, t.topic_order,
                   p.status
            FROM topics t
            LEFT JOIN student_topic_progress p
            ON t.topic_id = p.topic_id AND p.student_id = %s
            ORDER BY t.topic_order
            """,
            (student_id,)
        )
        topics = cursor.fetchall()

        unlocked = True
        for topic in topics:
            status = topic["status"] if topic["status"] else "not_started"

            col1, col2 = st.columns([3, 1])

            with col1:
                st.write(f"{topic['topic_order']}. {topic['topic_name']}")

            with col2:
                if status == "completed" or unlocked:
                    if st.button("Explain Topic", key=f"explain_{topic['topic_id']}"):
                        with st.spinner("AI is explaining..."):
                            explanation = explain_topic(topic["topic_name"])
                            st.session_state[f"exp_{topic['topic_id']}"] = explanation

            # ✅ FULL-WIDTH AI OUTPUT (BELOW COLUMNS)
            if f"exp_{topic['topic_id']}" in st.session_state:
                with st.expander("💡 AI Explanation", expanded=True):
                    st.write(st.session_state[f"exp_{topic['topic_id']}"])

        st.header("🧪 Mock Interview")

        cursor.execute(
            """
            SELECT t.topic_name
            FROM student_topic_progress p
            JOIN topics t ON p.topic_id = t.topic_id
            WHERE p.student_id = %s AND p.status = 'completed'
            """,
            (student_id,)
        )
        completed_topics = [row["topic_name"] for row in cursor.fetchall()]

        if not completed_topics:
            st.warning("Complete at least one topic to start a mock interview.")
        else:
            if st.button("Start Mock Interview"):
                with st.spinner("Preparing interview questions..."):
                    questions = generate_mock_questions(completed_topics)
                    st.session_state.mock_questions = questions

            if "mock_questions" in st.session_state:
                st.subheader("Interview Questions")
                st.write(st.session_state.mock_questions)

                answers = st.text_area("Your Answers (practice here)", height=200)

                if st.button("Get Feedback"):
                    if answers.strip() == "":
                        st.warning("Please write your answers before requesting feedback.")
                    else:
                        with st.spinner("AI is reviewing your answers..."):
                            feedback = evaluate_interview_answers(
                                completed_topics,
                                st.session_state.mock_questions,
                                answers
                            )
                            st.subheader("📝 Interview Feedback")
                            st.info(feedback)


        st.header("🗣️ Feedback for Trainer")
        cursor.execute(
            """
            SELECT user_id, name
            FROM users
            WHERE role = 'trainer'
            """
        )
        trainers = cursor.fetchall()

        if trainers:
            trainer_map = {t["name"]: t["user_id"] for t in trainers}

            selected_trainer = st.selectbox(
                "Select Trainer",
                options=trainer_map.keys()
            )

            rating = st.slider("Rating (1 = Poor, 5 = Excellent)", 1, 5, 3)
            comment = st.text_area("Your feedback")

            if st.button("Submit Feedback"):
                if comment.strip() == "":
                    st.warning("Please enter feedback text.")
                else:
                    cursor.execute(
                        """
                        INSERT INTO feedback (student_id, trainer_id, rating, comment)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (
                            student_id,
                            trainer_map[selected_trainer],
                            rating,
                            comment
                        )
                    )
                    conn.commit()
                    st.success("Feedback submitted successfully.")
        else:
            st.info("No trainers available for feedback.")

        st.header("🔍 Learn Anything ")

        free_query = st.text_input(
            "Ask any topic or question",
            placeholder="e.g. Explain Python decorators",
            key="free_learning_query"
        )

        if st.button("Explain", key="free_learning_btn"):
            if free_query.strip() == "":
                st.warning("Please enter a topic or question.")
            else:
                with st.spinner("AI is explaining..."):
                    explanation = free_learn(free_query)
                    st.info(explanation)

        cursor.close()
        conn.close()

# trainer part ####################################################################################
    elif role == "trainer":
        st.header("👨‍🏫 Trainer Page")
        st.subheader("📅 Student Attendance Summary")

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT u.name, a.attendance_date, a.entry_time, a.exit_time
            FROM attendance a
            JOIN users u ON a.student_id = u.user_id
            WHERE u.role = 'student'
            ORDER BY a.attendance_date DESC
            """
        )

        records = cursor.fetchall()

        if records:
            for r in records:
                st.write(
                    f"{r['name']} | {r['attendance_date']} | "
                    f"Entry: {r['entry_time']} | Exit: {r['exit_time']}"
                )
        else:
            st.info("No attendance records available.")


        st.subheader("📚 Student Topic Progress")
        cursor.execute(
            """
            SELECT u.name, t.topic_name, p.status
            FROM student_topic_progress p
            JOIN users u ON p.student_id = u.user_id
            JOIN topics t ON p.topic_id = t.topic_id
            ORDER BY u.name, t.topic_order
            """
        )

        progress = cursor.fetchall()

        if progress:
            for p in progress:
                st.write(
                    f"{p['name']} | {p['topic_name']} | {p['status']}"
                )
        else:
            st.info("No topic progress data available.")


        st.divider()
        st.subheader("🗣️ Student Feedback")

        cursor.execute(
            """
            SELECT s.name AS student_name,
                   f.rating,
                   f.comment,
                   f.created_at
            FROM feedback f
            JOIN users s ON f.student_id = s.user_id
            ORDER BY f.created_at DESC
            """
        )

        feedbacks = cursor.fetchall()

        if feedbacks:
            for f in feedbacks:
                st.write(
                    f"{f['student_name']} | Rating: {f['rating']} | "
                    f"{f['comment']}"
                )
        else:
            st.info("No feedback submitted yet.")


        cursor.close()
        conn.close()

    # owner view ################################################################

    elif role == "owner":
        st.header("🏢 Owner Page")
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT COUNT(*) AS total_students FROM users WHERE role = 'student'"
        )
        total_students = cursor.fetchone()["total_students"]
        cursor.execute(
            "SELECT COUNT(*) AS total_trainers FROM users WHERE role = 'trainer'"
        )
        total_trainers = cursor.fetchone()["total_trainers"]
        cursor.execute("""
            SELECT COUNT(DISTINCT student_id) AS active_today
            FROM attendance
            WHERE DATE(entry_time) = CURDATE()
        """)
        active_today = cursor.fetchone()["active_today"]

        st.subheader("📊 Platform Summary")
        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("Total Students", total_students)

        with col2:
            st.metric("Total Trainers", total_trainers)

        with col3:
            st.metric("Active Today", active_today)


        ############
        st.subheader("📅 Attendance Overview")

        cursor.execute(
            """
            SELECT
                COUNT(DISTINCT student_id) AS total_students,
                COUNT(*) AS total_entries,
                SUM(exit_time IS NOT NULL) AS completed_sessions
              FROM attendance a
              JOIN users u ON a.student_id = u.user_id
               WHERE u.role = 'student'
                """
        )

        att = cursor.fetchone()

        st.write(f"Students attended: {att['total_students']}")
        st.write(f"Total attendance entries: {att['total_entries']}")
        st.write(f"Completed sessions: {att['completed_sessions']}")


###########################################################
        st.subheader("🗣️ Feedback Overview")

        cursor.execute(
            """
            SELECT
                COUNT(*) AS total_feedback,
                AVG(rating) AS avg_rating
            FROM feedback
            """
        )

        fb = cursor.fetchone()

        st.write(f"Total feedback entries: {fb['total_feedback']}")
        if fb["avg_rating"]:
            st.write(f"Average rating: {round(fb['avg_rating'], 2)}")
        else:
            st.write("Average rating: N/A")

        st.divider()
        st.subheader("➕ Create Trainer Account")

        t_name = st.text_input("Trainer Name", key="owner_trainer_name")
        t_email = st.text_input("Trainer Email", key="owner_trainer_email")
        t_password = st.text_input(
            "Trainer Password",
            type="password",
            key="owner_trainer_password"
        )

        if st.button("Create Trainer"):
            if not t_name or not t_email or not t_password:
                st.warning("All fields are required.")
            else:
                cursor.execute(
                    "SELECT user_id FROM users WHERE email=%s",
                    (t_email,)
                )
                if cursor.fetchone():
                    st.error("Trainer email already exists.")
                else:
                    cursor.execute(
                        """
                        INSERT INTO users (name, email, password, role)
                        VALUES (%s, %s, %s, 'trainer')
                        """,
                        (t_name, t_email, t_password)
                    )
                    conn.commit()
                    st.success("Trainer account created successfully.")

        cursor.close()
        conn.close()

    else:
        st.error("Unknown role")

    if st.button("Logout"):
        st.session_state.user = None
        st.rerun()
