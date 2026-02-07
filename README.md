Follow the steps below to run the GenAI Training Institute Platform on your local machine.
Make sure you have the following installed:
Python 3.10+, 
MySQL Server & MySQL Workbench,
Git,
Groq API Key (for AI features)

Create .env File in your prject folder with:
DB_HOST=localhost,
DB_USER=root,
DB_PASSWORD=your_mysql_password,
DB_NAME=genai_training_db,
GROQ_API_KEY=your_groq_api_key

Run the Application using:
streamlit run app.py

Login & Usage:
Owner:
Can view platform summary,
Create trainer accounts,
View attendance & feedback reports,

Trainer:
View student attendance summary,
View feedback,

Student
Login marks attendance entry,
Learn topics using AI,
Take mock interviews,
Submit trainer feedback.
Exit button marks attendance exit time
