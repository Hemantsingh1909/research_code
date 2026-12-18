from student_record_manager import StudentRecordManager, StudentRecordManagerError

def add_reopen_search(student_id, name):
    manager = StudentRecordManager('students.json')
    try:
        manager.add_student(student_id, name)
        return manager.search_student(student_id)
    except StudentRecordManagerError as e:
        return str(e)

def delete_unknown(student_id):
    manager = StudentRecordManager('students.json')
    return manager.delete_student(student_id)

def open_corrupt(content):
    try:
        with open('students.json', 'w') as file:
            file.write(content)
        manager = StudentRecordManager('students.json')
        return manager.list_students()
    except StudentRecordManagerError as e:
        return str(e)

def mutate_list(student_id, name):
    manager = StudentRecordManager('students.json')
    try:
        manager.add_student(student_id, name)
        students = manager.list_students()
        students[0]['name'] = 'Mutated'
        return {'internal_count': len(students)}
    except StudentRecordManagerError as e:
        return str(e)
