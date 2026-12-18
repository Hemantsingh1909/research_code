from student_record_manager import StudentRecordManager

def add_reopen_search(student_id, name):
    manager = StudentRecordManager('students.json')
    result = manager.add_student(student_id, name)
    manager = StudentRecordManager('students.json')
    return manager.search_student(student_id)

def delete_unknown(student_id):
    manager = StudentRecordManager('students.json')
    return manager.delete_student(student_id)

def open_corrupt(content):
    with open('students.json', 'w') as file:
        file.write(content)
    try:
        manager = StudentRecordManager('students.json')
        return manager.list_students()
    except StorageError:
        return 'StorageError'

def mutate_list(student_id, name):
    manager = StudentRecordManager('students.json')
    manager.add_student(student_id, name)
    students = manager.list_students()
    students[0]['name'] = 'Mutated'
    return {'internal_count': len(students)}
