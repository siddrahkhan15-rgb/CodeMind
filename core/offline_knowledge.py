"""
CodeMind - Offline Knowledge Assistant

A lightweight, rule-based offline assistant.
- No internet connection.
- No external AI API.
- No additional packages.
- Supports differently worded basic questions.
- Provides explanations and practical examples.
- Uses a safe fallback for unsupported questions.

This is a curated offline knowledge system, not a generative AI model.
"""

import re
from difflib import SequenceMatcher


KNOWLEDGE = [
    {
        "topic": "Python",
        "aliases": ["python", "python programming", "python language"],
        "answer": """Python is a high-level, interpreted, general-purpose programming language.

It is popular because its syntax is simple and readable.

Key features:
- Easy to learn and understand.
- Supports object-oriented and procedural programming.
- Has a large standard library.
- Used in automation, web development, AI and data analysis.

Example:
```python
name = "CodeMind"
print("Hello", name)
```

Common applications include automation scripts, Flask applications, data processing and AI tools."""
    },
    {
        "topic": "Variables",
        "aliases": ["variable", "variables", "python variable"],
        "answer": """A variable is a named storage location used to hold a value in a program.

Python creates variables when values are assigned.

Example:
```python
name = "Alex"
age = 20
marks = 85.5
```

Here, name, age and marks are variables.

Variables make programs easier to maintain because values can be reused and changed."""
    },
    {
        "topic": "Data Types",
        "aliases": ["data type", "data types", "python data types", "types of data"],
        "answer": """Data types describe the kind of value stored in a variable.

Common Python data types:

- int: Whole numbers, such as 10.
- float: Decimal numbers, such as 10.5.
- str: Text, such as "Hello".
- bool: True or False.
- list: Ordered, changeable collection.
- tuple: Ordered, unchangeable collection.
- set: Collection of unique values.
- dict: Key-value pairs.

Example:
```python
age = 20
price = 99.5
name = "Alex"
is_student = True
```

You can check a value's type using type()."""
    },
    {
        "topic": "Functions",
        "aliases": ["function", "functions", "python function", "methods in python"],
        "answer": """A function is a reusable block of code that performs a particular task.

Functions reduce repetition and improve code organisation.

Example:
```python
def add(a, b):
    return a + b

result = add(10, 20)
print(result)
```

Here:
- def defines a function.
- add is the function name.
- a and b are parameters.
- return sends the result back.

Functions can accept inputs and return outputs."""
    },
    {
        "topic": "Loops",
        "aliases": ["loop", "loops", "for loop", "while loop", "iteration"],
        "answer": """Loops are used to execute a block of code repeatedly.

Python mainly provides two types:

1. for loop: Used to iterate over a sequence.
2. while loop: Repeats while a condition remains true.

Example:
```python
for number in range(1, 4):
    print(number)
```

Output:
1
2
3

A while loop example:
```python
count = 1
while count <= 3:
    print(count)
    count += 1
```

Loops are useful when processing collections or repeating operations."""
    },
    {
        "topic": "Conditional Statements",
        "aliases": ["conditional", "conditional statements", "if else", "if statement", "decision making"],
        "answer": """Conditional statements allow a program to make decisions based on conditions.

Python uses:
- if
- elif
- else

Example:
```python
marks = 75

if marks >= 90:
    print("Excellent")
elif marks >= 40:
    print("Pass")
else:
    print("Fail")
```

The program checks conditions and executes the matching block.

Conditional statements are used in validation, login systems and decision-making applications."""
    },
    {
        "topic": "Object-Oriented Programming",
        "aliases": ["oop", "object oriented programming", "object-oriented programming", "oops concepts"],
        "answer": """Object-Oriented Programming (OOP) is a programming approach based on classes and objects.

The four main principles are:

1. Encapsulation: Combining data and methods inside a class.
2. Inheritance: Creating a new class using an existing class.
3. Polymorphism: Allowing the same interface to have different behaviours.
4. Abstraction: Hiding implementation details and showing essential features.

Example:
```python
class Student:
    def __init__(self, name):
        self.name = name

    def display(self):
        print(self.name)

student = Student("Alex")
student.display()
```

OOP helps organise large programs and encourages code reuse."""
    },
    {
        "topic": "Class and Object",
        "aliases": ["class", "classes", "object", "objects", "class and object"],
        "answer": """A class is a blueprint used to create objects.

An object is an instance of a class.

Example:
```python
class Car:
    def __init__(self, brand):
        self.brand = brand

    def start(self):
        print("Car started")

car1 = Car("Toyota")
car1.start()
```

Here:
- Car is the class.
- car1 is an object.
- brand is an attribute.
- start() is a method.

Classes help organise related data and behaviour."""
    },
    {
        "topic": "Inheritance",
        "aliases": ["inheritance", "parent class", "child class", "derived class", "base class"],
        "answer": """Inheritance is an OOP concept in which a child class acquires properties and methods from a parent class.

Example:
```python
class Animal:
    def eat(self):
        print("Eating")

class Dog(Animal):
    def bark(self):
        print("Barking")

dog = Dog()
dog.eat()
dog.bark()
```

Dog inherits the eat() method from Animal.

Benefits:
- Code reuse.
- Better organisation.
- Easier maintenance.

Common types include single, multiple, multilevel, hierarchical and hybrid inheritance."""
    },
    {
        "topic": "Polymorphism",
        "aliases": ["polymorphism", "method overriding", "method overloading"],
        "answer": """Polymorphism means one interface can represent different behaviours.

For example, different classes can implement the same method differently.

Example:
```python
class Dog:
    def sound(self):
        return "Bark"

class Cat:
    def sound(self):
        return "Meow"

for animal in [Dog(), Cat()]:
    print(animal.sound())
```

The same sound() method produces different results.

Polymorphism improves flexibility and makes code easier to extend."""
    },
    {
        "topic": "Encapsulation",
        "aliases": ["encapsulation", "data hiding"],
        "answer": """Encapsulation is the OOP principle of combining data and methods inside a class and controlling access to the data.

Example:
```python
class Account:
    def __init__(self):
        self.__balance = 1000

    def get_balance(self):
        return self.__balance

account = Account()
print(account.get_balance())
```

The double underscore triggers Python's name-mangling mechanism.

Encapsulation helps protect internal state and maintain controlled access."""
    },
    {
        "topic": "Abstraction",
        "aliases": ["abstraction", "abstract class", "abstract method"],
        "answer": """Abstraction means hiding unnecessary implementation details and exposing only essential functionality.

For example, when using a car, a driver operates the steering wheel and pedals without needing to understand every internal engine mechanism.

In Python, abstraction can be implemented using the abc module.

Example:
```python
from abc import ABC, abstractmethod

class Shape(ABC):
    @abstractmethod
    def area(self):
        pass
```

Abstraction reduces complexity and defines common interfaces."""
    },
    {
        "topic": "Lists",
        "aliases": ["list", "lists", "python list"],
        "answer": """A list is an ordered and mutable collection in Python.

Lists can contain duplicate values and different data types.

Example:
```python
numbers = [10, 20, 30]
numbers.append(40)

print(numbers)
print(numbers[0])
```

Output:
[10, 20, 30, 40]
10

Common operations include append(), remove(), pop(), sort() and slicing."""
    },
    {
        "topic": "Tuples",
        "aliases": ["tuple", "tuples", "python tuple"],
        "answer": """A tuple is an ordered and immutable collection in Python.

Unlike lists, tuple elements cannot normally be reassigned after creation.

Example:
```python
coordinates = (10, 20)
print(coordinates[0])
```

Tuples are useful for fixed collections of values and can be used as dictionary keys when their contents are hashable."""
    },
    {
        "topic": "Dictionaries",
        "aliases": ["dictionary", "dictionaries", "dict", "key value pairs"],
        "answer": """A dictionary stores information as key-value pairs.

Dictionaries are mutable and keys must be unique and hashable.

Example:
```python
student = {
    "name": "Alex",
    "age": 20
}

print(student["name"])
student["age"] = 21
```

Dictionaries are useful for structured records, configuration settings and fast key-based lookups."""
    },
    {
        "topic": "Sets",
        "aliases": ["set", "sets", "python set"],
        "answer": """A set is an unordered collection of unique elements.

Sets automatically remove duplicate values.

Example:
```python
numbers = {1, 2, 2, 3}
print(numbers)
```

A set can be used for:
- Removing duplicates.
- Membership testing.
- Union, intersection and difference operations."""
    },
    {
        "topic": "Strings",
        "aliases": ["string", "strings", "string manipulation", "python string"],
        "answer": """A string is a sequence of characters used to represent text.

Python strings are immutable.

Example:
```python
message = "Hello CodeMind"

print(message.upper())
print(message.lower())
print(message[0])
print(message.replace("Hello", "Welcome"))
```

Useful operations include slicing, concatenation, searching and formatting.

Strings are widely used for text processing and user input."""
    },
    {
        "topic": "Data Structures and Algorithms",
        "aliases": ["dsa", "data structures and algorithms", "data structure", "data structures", "algorithms"],
        "answer": """Data Structures and Algorithms (DSA) is the study of organising data and solving problems efficiently.

Data structures:
- Array: Stores elements in an indexed sequence.
- Linked list: Stores connected nodes.
- Stack: Follows LIFO.
- Queue: Follows FIFO.
- Tree: Represents hierarchical data.
- Graph: Represents connected vertices.
- Hash table: Stores key-value pairs.

Algorithms include searching, sorting, traversal and dynamic programming.

DSA is important for problem-solving, software development and technical interviews."""
    },
    {
        "topic": "Arrays",
        "aliases": ["array", "arrays", "array data structure"],
        "answer": """An array is a data structure that stores elements in an indexed sequence.

In traditional arrays, elements are generally stored in contiguous memory locations and have a common data type.

Example using Python:
```python
numbers = [10, 20, 30]

print(numbers[0])
print(numbers[1])
```

Accessing an element by index is generally O(1).

Python lists are dynamic arrays in their common implementation, but Python lists are more flexible than traditional fixed-size arrays."""
    },
    {
        "topic": "Stack",
        "aliases": ["stack", "stack data structure", "lifo"],
        "answer": """A stack is a linear data structure that follows LIFO: Last In, First Out.

The last inserted element is removed first.

Main operations:
- push: Insert an element.
- pop: Remove the top element.
- peek: View the top element.

Example:
```python
stack = []
stack.append(10)
stack.append(20)

print(stack.pop())
```

Output: 20

Stacks are used in function calls, undo operations and expression evaluation."""
    },
    {
        "topic": "Queue",
        "aliases": ["queue", "queue data structure", "fifo"],
        "answer": """A queue is a linear data structure that follows FIFO: First In, First Out.

The first inserted element is removed first.

Main operations:
- Enqueue: Add an element.
- Dequeue: Remove an element.
- Front: View the first element.

Example:
```python
from collections import deque

queue = deque()
queue.append(10)
queue.append(20)

print(queue.popleft())
```

Output: 10

Queues are used in scheduling, buffering and task processing."""
    },
    {
        "topic": "Linked List",
        "aliases": ["linked list", "linked lists", "node based list"],
        "answer": """A linked list is a linear data structure made up of nodes.

Each node stores data and a reference to another node.

Types:
- Singly linked list.
- Doubly linked list.
- Circular linked list.

Advantages:
- Dynamic size.
- Efficient insertion and deletion when the required node is known.

Disadvantages:
- No direct indexed access.
- Extra memory is required for references."""
    },
    {
        "topic": "Time Complexity",
        "aliases": ["time complexity", "big o", "big-o notation", "algorithm complexity"],
        "answer": """Time complexity describes how an algorithm's running time grows as the input size increases.

Common complexities:

- O(1): Constant time.
- O(log n): Logarithmic time.
- O(n): Linear time.
- O(n log n): Linearithmic time.
- O(n²): Quadratic time.

Example:
```python
for number in numbers:
    print(number)
```

The loop processes each element once, so its time complexity is O(n).

Big O notation helps compare algorithm efficiency as input size grows."""
    },
    {
        "topic": "Searching Algorithms",
        "aliases": ["searching", "searching algorithms", "linear search", "binary search"],
        "answer": """Searching algorithms find a particular value in a collection.

1. Linear Search:
Checks elements one by one.
Time complexity: O(n).

2. Binary Search:
Repeatedly divides a sorted search range into halves.
Time complexity: O(log n).

Binary search requires sorted data.

Example:
```python
def binary_search(arr, target):
    left, right = 0, len(arr) - 1

    while left <= right:
        mid = (left + right) // 2

        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            left = mid + 1
        else:
            right = mid - 1

    return -1
```"""
    },
    {
        "topic": "Sorting Algorithms",
        "aliases": ["sorting", "sorting algorithms", "bubble sort", "merge sort", "quick sort"],
        "answer": """Sorting algorithms arrange data in a particular order.

Common algorithms:

- Bubble Sort: Repeatedly swaps adjacent elements. O(n²) average and worst case.
- Selection Sort: Selects the smallest remaining element. O(n²).
- Insertion Sort: Inserts each element into its correct position. O(n²) average and worst case.
- Merge Sort: Uses divide and conquer. O(n log n).
- Quick Sort: Uses partitioning. O(n log n) average, O(n²) worst case.

Sorting makes data easier to search, analyse and organise."""
    },
    {
        "topic": "Recursion",
        "aliases": ["recursion", "recursive function", "recursive programming"],
        "answer": """Recursion is a technique in which a function calls itself to solve a smaller version of a problem.

A recursive function needs:
1. A base case to stop recursion.
2. A recursive case to reduce the problem.

Example:
```python
def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n - 1)

print(factorial(5))
```

Output: 120

Recursion is useful in tree traversal, divide-and-conquer algorithms and backtracking."""
    },
    {
        "topic": "SQL",
        "aliases": ["sql", "structured query language", "sql queries"],
        "answer": """SQL stands for Structured Query Language.

It is used to communicate with relational databases.

Common SQL commands:

- SELECT: Retrieve data.
- INSERT: Add records.
- UPDATE: Modify records.
- DELETE: Remove records.
- CREATE: Create database objects.
- ALTER: Change database structure.
- DROP: Remove database objects.

Example:
```sql
SELECT name, age
FROM students
WHERE age > 18;
```

SQL is used in applications that store and retrieve structured information."""
    },
    {
        "topic": "Database",
        "aliases": ["database", "databases", "dbms", "database management system"],
        "answer": """A database is an organised collection of data that can be stored, accessed and managed.

A DBMS (Database Management System) is software used to manage databases.

Examples:
- MySQL.
- PostgreSQL.
- SQLite.
- Oracle Database.

Benefits:
- Organised data storage.
- Efficient querying.
- Data integrity.
- Access control.
- Backup and recovery.

Relational databases store data in tables containing rows and columns."""
    },
    {
        "topic": "SQL Joins",
        "aliases": ["sql join", "sql joins", "inner join", "left join", "right join", "full outer join"],
        "answer": """SQL JOIN operations combine related rows from two or more tables.

Common types:

- INNER JOIN: Returns matching rows from both tables.
- LEFT JOIN: Returns all rows from the left table and matching rows from the right.
- RIGHT JOIN: Returns all rows from the right table and matching rows from the left.
- FULL OUTER JOIN: Returns matching and non-matching rows from both tables.

Example:
```sql
SELECT students.name, courses.course_name
FROM students
INNER JOIN courses
ON students.course_id = courses.id;
```

JOINs are useful when related information is stored in separate tables."""
    },
    {
        "topic": "API",
        "aliases": ["api", "apis", "application programming interface", "rest api", "restful api"],
        "answer": """An API stands for Application Programming Interface.

It defines how different software systems communicate with each other.

For example, a weather application may use an API to request weather information from a server.

Common HTTP methods:
- GET: Retrieve information.
- POST: Submit or create information.
- PUT: Replace a resource.
- PATCH: Partially update a resource.
- DELETE: Remove a resource.

APIs are commonly used in web applications, mobile applications and software integrations."""
    },
    {
        "topic": "HTTP",
        "aliases": ["http", "https", "http protocol", "hypertext transfer protocol"],
        "answer": """HTTP stands for Hypertext Transfer Protocol.

It is an application-layer protocol used for communication between clients and web servers.

HTTPS is HTTP protected by TLS encryption.

Common HTTP status codes:
- 200: OK.
- 201: Created.
- 400: Bad Request.
- 401: Unauthorized.
- 403: Forbidden.
- 404: Not Found.
- 500: Internal Server Error.

HTTP requests and responses form the foundation of web communication."""
    },
    {
        "topic": "Git",
        "aliases": ["git", "version control", "git commands", "source control"],
        "answer": """Git is a distributed version control system used to track changes in source code.

Important commands:

```bash
git init
git status
git add .
git commit -m "Initial commit"
git log
git branch
git merge
```

Benefits:
- Tracks code changes.
- Supports collaboration.
- Allows developers to restore earlier versions.
- Supports branching and merging.

Git is widely used in software development."""
    },
    {
        "topic": "GitHub",
        "aliases": ["github", "git hub", "github repository", "remote repository"],
        "answer": """GitHub is an online platform for hosting and collaborating on Git repositories.

It provides:
- Repository hosting.
- Pull requests.
- Issues and project tracking.
- Code reviews.
- Collaboration tools.
- GitHub Actions for automation.

Git and GitHub are different:
- Git is a version control tool.
- GitHub is a platform that hosts Git repositories.

A project README, clean folder structure and meaningful commits help make a GitHub portfolio more professional."""
    },
    {
        "topic": "Artificial Intelligence",
        "aliases": ["artificial intelligence", "ai", "intelligent systems"],
        "answer": """Artificial Intelligence (AI) is a field of computer science focused on building systems that perform tasks associated with human intelligence.

Examples of AI applications:
- Virtual assistants.
- Recommendation systems.
- Image recognition.
- Language understanding.
- Intelligent automation.

AI is a broad field that includes areas such as machine learning, deep learning, natural language processing and generative AI."""
    },
    {
        "topic": "Machine Learning",
        "aliases": ["machine learning", "ml", "machine learning model"],
        "answer": """Machine Learning (ML) is a branch of AI in which systems learn patterns from data to make predictions or decisions.

Main types:

1. Supervised learning: Learns from labelled data.
2. Unsupervised learning: Finds patterns in unlabelled data.
3. Reinforcement learning: Learns through actions and rewards.

Examples:
- Spam detection.
- Price prediction.
- Customer segmentation.
- Recommendation systems.

Machine learning models require suitable data, training and evaluation."""
    },
    {
        "topic": "Deep Learning",
        "aliases": ["deep learning", "neural network", "neural networks"],
        "answer": """Deep Learning is a subfield of machine learning that uses neural networks with multiple layers.

It is especially useful for learning complex patterns from large datasets.

Applications include:
- Image recognition.
- Speech recognition.
- Natural language processing.
- Autonomous systems.

Deep learning often requires substantial data and computational resources."""
    },
    {
        "topic": "Generative AI",
        "aliases": ["generative ai", "genai", "gen ai", "generative artificial intelligence"],
        "answer": """Generative AI is a branch of AI that creates new content based on patterns learned from training data.

It can generate:
- Text.
- Images.
- Audio.
- Video.
- Code.

Examples include text assistants, image generators and code assistants.

Large Language Models are commonly used for text generation.

Generative AI systems can produce incorrect information, so their outputs should be checked."""
    },
    {
        "topic": "Large Language Models",
        "aliases": ["large language model", "large language models", "llm", "llms"],
        "answer": """A Large Language Model (LLM) is an AI model trained on large amounts of text to understand and generate language.

LLMs can perform tasks such as:
- Answering questions.
- Summarising text.
- Generating code.
- Translating languages.
- Extracting information.

Many modern LLMs use the Transformer architecture.

Their responses are generated from learned patterns and context, so they can sometimes produce inaccurate information."""
    },
    {
        "topic": "RAG",
        "aliases": ["rag", "retrieval augmented generation", "retrieval-augmented generation"],
        "answer": """RAG stands for Retrieval-Augmented Generation.

It combines information retrieval with language generation.

Basic workflow:

1. A user asks a question.
2. The system searches a knowledge source.
3. Relevant information is retrieved.
4. The retrieved information is added to the context.
5. A language model generates an answer using that context.

Benefits:
- Can use external or private knowledge.
- Helps provide context-specific answers.
- Can support source-based responses.

RAG is commonly used in document assistants, codebase assistants and knowledge management systems."""
    },
    {
        "topic": "Prompt Engineering",
        "aliases": ["prompt engineering", "prompts", "prompt design"],
        "answer": """Prompt Engineering is the process of designing clear instructions for an AI model to produce useful responses.

Good prompts often include:
- A clear task.
- Relevant context.
- Constraints.
- Desired output format.
- Examples when necessary.

Example:

Instead of:
"Explain Python."

Use:
"Explain Python functions in simple language, include one beginner-friendly code example and describe the output."

Clear prompts help guide model responses, although they do not guarantee correctness."""
    },
    {
        "topic": "Natural Language Processing",
        "aliases": ["natural language processing", "nlp", "language processing"],
        "answer": """Natural Language Processing (NLP) is a field of AI that enables computers to process and work with human language.

Common tasks:
- Text classification.
- Sentiment analysis.
- Translation.
- Named entity recognition.
- Text summarisation.
- Question answering.

NLP is used in chatbots, search engines, translation systems and document analysis."""
    },
    {
        "topic": "Streamlit",
        "aliases": ["streamlit", "streamlit framework", "streamlit app"],
        "answer": """Streamlit is a Python framework for building interactive data applications and prototypes.

It allows developers to create web interfaces using Python.

Example:
```python
import streamlit as st

st.title("My Application")
name = st.text_input("Enter your name")

if name:
    st.write("Hello", name)
```

Common features include:
- Buttons and input fields.
- File upload.
- Charts and tables.
- Session state.
- Multiple pages and layouts.

It is useful for quickly creating demos and dashboards."""
    },
    {
        "topic": "Flask",
        "aliases": ["flask", "flask framework", "python flask"],
        "answer": """Flask is a lightweight Python web framework used to build web applications and APIs.

Example:
```python
from flask import Flask

app = Flask(__name__)

@app.route("/")
def home():
    return "Hello World"

if __name__ == "__main__":
    app.run(debug=True)
```

Flask provides routing and request handling while allowing developers to choose additional libraries as needed.

It is suitable for small applications, prototypes and backend services."""
    },
    {
        "topic": "Operating System",
        "aliases": ["operating system", "os", "operating systems"],
        "answer": """An Operating System (OS) is system software that manages computer hardware and software resources.

Main responsibilities:
- Process management.
- Memory management.
- File management.
- Device management.
- Security.
- User interaction.

Examples include Windows, Linux, macOS and Android.

The operating system acts as an interface between users, applications and computer hardware."""
    },
    {
        "topic": "Computer Networks",
        "aliases": ["computer network", "computer networks", "networking", "cn"],
        "answer": """A computer network is a group of connected devices that communicate and share resources.

Common types:
- LAN: Local Area Network.
- MAN: Metropolitan Area Network.
- WAN: Wide Area Network.

Important concepts:
- IP address.
- Router and switch.
- DNS.
- TCP and UDP.
- HTTP and HTTPS.

Networks enable communication, file sharing and internet access."""
    },
    {
        "topic": "Docker",
        "aliases": ["docker", "containerization", "containers", "docker container"],
        "answer": """Docker is a platform used to build, package and run applications in containers.

A container bundles an application with its required dependencies.

Important concepts:
- Image: A template used to create containers.
- Container: A running instance of an image.
- Dockerfile: Instructions for building an image.
- Docker Hub: A registry for sharing images.

Benefits:
- Consistent environments.
- Easier deployment.
- Isolation.
- Portability.

Docker helps reduce differences between development and deployment environments."""
    },
    {
        "topic": "Cloud Computing",
        "aliases": ["cloud computing", "cloud", "cloud services"],
        "answer": """Cloud Computing means using computing resources over a network instead of managing all infrastructure locally.

Common service models:
- IaaS: Infrastructure as a Service.
- PaaS: Platform as a Service.
- SaaS: Software as a Service.

Examples of cloud providers include AWS, Microsoft Azure and Google Cloud.

Benefits include scalability, flexible resource usage and reduced infrastructure maintenance."""
    },
    {
        "topic": "Exception Handling",
        "aliases": ["exception handling", "exceptions", "try except", "error handling"],
        "answer": """Exception handling is used to manage runtime errors without abruptly stopping a program.

Python uses try, except, else and finally.

Example:
```python
try:
    number = int(input("Enter a number: "))
    print(10 / number)
except ValueError:
    print("Please enter a valid integer")
except ZeroDivisionError:
    print("Cannot divide by zero")
finally:
    print("Execution completed")
```

Exception handling makes programs more reliable and helps manage unexpected situations."""
    },
    {
        "topic": "JSON",
        "aliases": ["json", "javascript object notation", "json format"],
        "answer": """JSON stands for JavaScript Object Notation.

It is a lightweight text format used to exchange structured data between applications.

Example:
```json
{
  "name": "Alex",
  "age": 20,
  "student": true
}
```

Python provides the json module to work with JSON.

Common operations:
- json.loads(): Convert JSON text into Python data.
- json.dumps(): Convert Python data into JSON text.
- json.load(): Read JSON from a file.
- json.dump(): Write JSON to a file.

JSON is commonly used in APIs and configuration files."""
    },
    {
        "topic": "List vs Tuple",
        "aliases": ["list vs tuple", "difference between list and tuple", "list and tuple difference"],
        "answer": """Both lists and tuples store ordered collections in Python.

| Feature | List | Tuple |
|---|---|---|
| Mutability | Mutable | Immutable |
| Syntax | [1, 2] | (1, 2) |
| Modification | Can be modified | Cannot be reassigned |
| Use | Changeable data | Fixed data |

Example:
```python
my_list = [1, 2, 3]
my_list[0] = 10

my_tuple = (1, 2, 3)
```

Use a list when the collection needs modification and a tuple when it represents fixed values."""
    },
    {
        "topic": "AI vs Machine Learning",
        "aliases": ["ai vs ml", "difference between ai and ml", "artificial intelligence vs machine learning"],
        "answer": """Artificial Intelligence and Machine Learning are related but not identical.

| AI | Machine Learning |
|---|---|
| Broad field of intelligent systems | Subfield of AI |
| Includes several approaches | Learns patterns from data |
| Can use rules or learning | Uses algorithms trained on data |

Example:
A rule-based chess program is an AI system, while a model trained to predict house prices is a machine learning application.

Machine Learning is one way to build AI systems."""
    },
    {
        "topic": "Compiler vs Interpreter",
        "aliases": ["compiler vs interpreter", "difference between compiler and interpreter", "compiler and interpreter"],
        "answer": """A compiler and an interpreter are used to translate or execute programming languages.

Compiler:
- Translates source code into another form before execution.
- Often produces an executable or intermediate representation.

Interpreter:
- Executes program instructions through an interpreter runtime.
- Commonly performs execution while processing the program.

The distinction is not always absolute: modern languages may use compilation, interpretation and just-in-time compilation together.

Both help a computer execute programs written in higher-level languages."""
    },
    {
        "topic": "Stack vs Queue",
        "aliases": ["stack vs queue", "difference between stack and queue", "stack and queue difference"],
        "answer": """Stack and Queue are linear data structures.

| Stack | Queue |
|---|---|
| LIFO | FIFO |
| Last inserted item removed first | First inserted item removed first |
| Push and pop | Enqueue and dequeue |
| Example: Undo operation | Example: Printer queue |

A stack is useful when the latest item must be processed first.

A queue is useful when items should be processed in arrival order."""
    },
    {
        "topic": "GET vs POST",
        "aliases": ["get vs post", "difference between get and post", "http get and post"],
        "answer": """GET and POST are HTTP request methods.

GET:
- Used to retrieve information.
- Parameters are commonly included in the URL.
- Should not be used to change server state.

POST:
- Used to submit data for processing or resource creation.
- Data is commonly sent in the request body.
- Often used for forms and creating resources.

Both methods can be used in APIs. Sensitive information still requires HTTPS and appropriate security controls."""
    },
    {
        "topic": "Software Testing",
        "aliases": ["software testing", "testing", "unit testing", "integration testing"],
        "answer": """Software testing is the process of checking whether software behaves as expected and identifying defects.

Common types:
- Unit testing: Tests individual components.
- Integration testing: Tests interactions between components.
- System testing: Tests the complete system.
- Acceptance testing: Checks whether requirements are satisfied.

Example using Python:
```python
def add(a, b):
    return a + b

def test_add():
    assert add(2, 3) == 5
```

Testing improves reliability and helps detect problems before release."""
    },
]


STOP_WORDS = {
    "what", "is", "are", "the", "a", "an", "in", "of", "to",
    "for", "and", "or", "on", "with", "explain", "describe",
    "define", "tell", "me", "about", "please", "give", "show",
    "how", "does", "do", "can", "you", "work", "works",
    "meaning", "example", "examples", "simple", "easy",
    "understand", "understanding", "basics", "basic",
    "concept", "concepts", "write", "short", "note",
    "notes", "difference", "between", "compare"
}


def _normalize(text):
    """Normalize text for matching."""
    text = str(text).lower().strip()
    text = re.sub(r"[^a-z0-9+#.\s-]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


def _tokens(text):
    """Return meaningful words from text."""
    words = re.findall(r"[a-z0-9+#]+", _normalize(text))
    return {
        word for word in words
        if word not in STOP_WORDS and len(word) > 1
    }


def _similarity(first, second):
    """Calculate simple text similarity."""
    return SequenceMatcher(
        None,
        _normalize(first),
        _normalize(second)
    ).ratio()


def _score_entry(question, entry):
    """Score a knowledge entry against a question."""
    normalized_question = _normalize(question)
    question_tokens = _tokens(question)

    best_score = 0.0

    for alias in entry["aliases"]:
        normalized_alias = _normalize(alias)

        # Exact phrase matching receives the strongest score.
        if normalized_alias and normalized_alias in normalized_question:
            score = 10.0 + len(normalized_alias.split())
            best_score = max(best_score, score)
            continue

        alias_tokens = _tokens(alias)

        if not alias_tokens or not question_tokens:
            continue

        overlap = len(alias_tokens & question_tokens)

        if overlap:
            coverage = overlap / len(alias_tokens)
            precision = overlap / len(question_tokens)

            score = (coverage * 4.0) + (precision * 2.0)

            if coverage == 1.0:
                score += 2.0

            best_score = max(best_score, score)

        # Small allowance for minor spelling differences.
        elif len(alias_tokens) == 1 and len(question_tokens) <= 5:
            alias_word = next(iter(alias_tokens))

            for word in question_tokens:
                if len(word) >= 5 and len(alias_word) >= 5:
                    ratio = _similarity(alias_word, word)

                    if ratio >= 0.88:
                        best_score = max(best_score, 2.0)

    return best_score


def answer_offline_question(question):
    """
    Answer a supported general question using local knowledge.

    Returns:
        dict: Answer information if a suitable topic is found.
        None: If the question is unsupported or invalid.
    """
    if not isinstance(question, str):
        return None

    question = question.strip()

    if not question or len(question) > 1000:
        return None

    question_tokens = _tokens(question)

    if not question_tokens:
        return None

    best_entry = None
    best_score = 0.0

    for entry in KNOWLEDGE:
        score = _score_entry(question, entry)

        if score > best_score:
            best_score = score
            best_entry = entry

    # Avoid unrelated answers for questions with weak matches.
    if best_entry is None or best_score < 2.5:
        return None

    answer = best_entry["answer"]

    return {
        "status": "answered",
        "mode": "offline",
        "topic": best_entry["topic"],
        "answer": answer,
        "message": answer,
    }


def get_supported_topics():
    """Return the names of all built-in knowledge topics."""
    return [entry["topic"] for entry in KNOWLEDGE]