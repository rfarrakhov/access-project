import pandas as pd
import numpy as np
import time
import datetime
from datetime import timedelta
import os
import shutil
from shutil import copyfile
import duckdb
from sqlalchemy import create_engine
from sqlalchemy import Float, Text, Date, Time, Integer
import QueriesSales
import pyodbc
from dotenv import load_dotenv
load_dotenv()

class Sales():  
    
    def __init__(self):
        self._date = datetime.date.today()
        self.weekday_mark = (datetime.date.today().weekday() == 1)
        self.sales_check_mark = self._sales_check
        self._salesFrame = None
        self._sales_funcs = { True:self._sales_week, False:self._sales_day }
        self._month_files = []
        ##########  Зависимости для продаж  ##########
        self._path_istin_prodazhi = os.getenv('path_istin_prodazhi')
        self._path_nomenclatura = os.getenv('path_nomenclatura')
        self._path_contagenti = os.getenv('path_contagenti')
        self._path_rzc =  os.getenv('path_rzc')
        self._path_dtypes = os.getenv('path_dtypes')
        self._path_oboroti = os.getenv('path_oboroti')
        self._path_update_rzc = os.getenv('path_update_rzc')
        ##########  Куда копируем   ##########
        self._path_destination = os.getenv('path_destination')
        self._tuesday_list = pd.Series([
            "list of regions"
            ])
        self._other_days_list = pd.Series([
            "list of regions"
            ])
        self._dict_digit_month = {
                1: "Январь",
                2: "Февраль",
                3: "Март",
                4: "Апрель",
                5: "Май",
                6: "Июнь",
                7: "Июль",
                8: "Август",
                9: "Сентябрь",
                10: "Октябрь",
                11: "Ноябрь",
                12: "Декабрь"
            }
        self._dict_month_digit = {
            "Январь": 1,
            "Февраль": 2,
            "Март": 3,
            "Апрель": 4,
            "Май": 5,
            "Июнь": 6,
            "Июль": 7,
            "Август": 8,
            "Сентябрь": 9,
            "Октябрь": 10,
            "Ноябрь": 11,
            "Декабрь": 12, 
        }
        self._df_dtypes = { 'column': 'float64',
                            'column': 'float64',
                            'column': 'float64',
                            'column': 'float64',
                            'column': 'float64',
                            'column': 'float64',
                            'column': 'float64',
                            'column': 'float64',
                            'column': 'O',
                            'column': 'float64',
                            'column': 'O',
                            'column': 'float64',
                            'column': 'O',
                            'column': 'O',
                            'column': 'float64',
                            'column': 'O',
                            'column': 'float64',
                            'column': 'float64',
                            'column': 'O',
                            'column': 'O',
                            'column': 'O',
                            'column': 'float64',
                            'column': 'float64',
                            'column': 'O',
                            'column': 'O'
                        }
        self._tuesday_list_WithDates = self._joinDateToList(self._tuesday_list)
        self._other_days_list_WithDates = self._joinDateToList(self._other_days_list)
        self._lists_dict = {True:self._tuesday_list_WithDates, False:self._other_days_list_WithDates}    
        ##########  Зависимости для заливки в Access    ##########
        self._access_sample_path = os.getenv('access_sample_path')
        self._access_path_for_searching = os.getenv('access_path_for_searching')
        #Для копирования файла "шаблон"
        self._access_old_path = f"{os.getenv('access_path_for_searching')}{self._access_name(delta=2)}"
        #Для создания нового файла
        self._access_final_path = f"{os.getenv('access_path_for_searching')}{self._access_name()}"
        #Для создания нового файла за месяц
        self._access_month_path = f"{os.getenv('access_path_for_searching')} {datetime.date.today().strftime('%Y')} {self._dict_digit_month.get(int((pd.to_datetime(datetime.date.today())-timedelta(days=30)).strftime('%m')))} полный.accdb"
        #Для перемещения в Маркетологи
        self._access_move_path = f"{os.getenv('access_move_path')}{self._access_name()}"

    def _access_name(self, delta=1):
        year = (pd.to_datetime(self._date,dayfirst=True) - timedelta(days=delta)).strftime('%Y')
        month = self._dict_digit_month.get(int((pd.to_datetime(self._date,dayfirst=True) - timedelta(days=delta)).strftime('%m')))
        yesterday = (pd.to_datetime(self._date, dayfirst=True) - timedelta(days=delta)).strftime('%d')
        return f"Продажи {year} {month} 1 - {yesterday}.accdb"
    
    def customize_date(self, date:str, set_weekday_mark = (datetime.date.today().weekday() == 1)): 
        self.weekday_mark = set_weekday_mark
        self._date = datetime.datetime.strptime(date,'%d.%m.%Y')
        self._access_old_path = f"{os.getenv('access_move_path')}{self._access_name(delta=2)}"
        self._access_final_path = f"{os.getenv('access_move_path')}{self._access_name()}"
        
        if set_weekday_mark == True:
            self._tuesday_list_WithDates = self._joinDateToList(self._tuesday_list, date)
        
        else:
            self._other_days_list_WithDates = self._joinDateToList(self._other_days_list, date)
        
        self._lists_dict = {True:self._tuesday_list_WithDates, False:self._other_days_list_WithDates}
        self.update_sales_check_mark()
    
    def  _actuall_file(self):
        return os.getenv('access_move_path') + list(pd.Series(os.listdir(os.getenv('access_move_path')))[pd.Series(os.listdir(os.getenv('access_move_path'))).str.split('.').str[1] == 'accdb'])[0]
        
    def _create_new_actuall_file(self) -> str : 
        return os.getenv('access_move_path') + f'Продажи {datetime.date.today().strftime('%Y')} {self._dict_digit_month.get(int(datetime.date.today().strftime('%m')))} 1 - {int(datetime.date.today().strftime('%d'))-1}.accdb'
    
    def update_sales_check_mark(self):
        self.sales_check_mark = self._sales_check

    def sales(self):
        return self._salesFrame
    
    def _joinDateToList(self, arr:pd.Series(), date=False) -> pd.Series():
        
        if date == False:
            return arr + " " + str(datetime.date.today().strftime('%d.%m.%Y')) + '.txt' 
        else:
            return arr + " " + str(date) + '.txt'

    def _sales_check(self) -> bool():
    
        dir_list = pd.Series(os.listdir(self._path_oboroti))

        if self.weekday_mark == True:
            check1 = dir_list[dir_list.str[-14:-4] == self._tuesday_list_WithDates.str.split(' ').str[-1].str.replace('.txt','').unique()[0]].__len__() == 26
        else:
            check1 = dir_list[dir_list.str[-14:-4] == self._tuesday_list_WithDates.str.split(' ').str[-1].str.replace('.txt','').unique()[0]].__len__() == 59


        if self.weekday_mark == True:
            check2 = self._tuesday_list.isin(dir_list[dir_list.str[-14:-4] == self._tuesday_list_WithDates.str.split(' ').str[-1].str.replace('.txt','').unique()[0]].str[0:-15].values).all()
        else:
            check2 = self._other_days_list.isin(dir_list[dir_list.str[-14:-4] == self._tuesday_list_WithDates.str.split(' ').str[-1].str.replace('.txt','').unique()[0]].str[0:-15].values).all()

        return check1 and check2
    
    def create_sales(self):
        if self.sales_check_mark() == False:
            raise Warning('Текст ошибки')
        
        try:
            self._download_data()
        
        except Exception as _e:
            raise Warning(_e)
            
        self._salesFrame = self._sales_funcs[self.weekday_mark]()
    
    def _sales_day(self) -> pd.DataFrame():
        true_sales = pd.read_csv(self._path_istin_prodazhi, delimiter=';') 
        nomenklatura = pd.read_csv(self._path_nomenclatura, delimiter=';')
        contragenti = pd.read_csv(self._path_contagenti, delimiter=';').astype({'Код':int})
        rzc = pd.read_csv(self._path_rzc, delimiter=',')
        dtypes = pd.read_json(self._path_dtypes, orient='index').to_dict()[0]
        con = duckdb.connect()
        con.create_function('check_to_num', QueriesSales.check_to_num)

        con.query(QueriesSales.create_nalichie)
        con.query(QueriesSales.create_empty_istin_prodazhi)
        for i in self._lists_dict[self.weekday_mark]:
                print(i)
                region = pd.read_csv(self._path_destination+i, delimiter='	',  decimal=',', low_memory=False).astype(dtypes)
                if len(region) == 0:
                        continue
                con.query(QueriesSales.create_region)
                con.query(QueriesSales.create_dates_without_group)
                con.query(QueriesSales.create_last_date)
                con.query(QueriesSales.create_dates)
                con.query(QueriesSales.create_target_dates)
                con.query(QueriesSales.create_TrueSales_day)
                con.query(QueriesSales.drop_dates_without_group)
                con.query(QueriesSales.drop_last_date)
                con.query(QueriesSales.drop_dates)
                con.query(QueriesSales.drop_target_dates)
                con.query(QueriesSales.drop_region)
        
        to_return = con.query(""" SELECT * FROM "истинные продажи сегодня" """).df()
        con.close()
        return to_return
 
    def _sales_week(self) -> pd.DataFrame():
        
        true_sales = pd.read_csv(self._path_istin_prodazhi, delimiter=';')
        nomenklatura = pd.read_csv(self._path_nomenclatura, delimiter=';')
        contragenti = pd.read_csv(self._path_contagenti, delimiter=';').astype({'Код':int})
        rzc = pd.read_csv(self._path_rzc, delimiter=',')
        dtypes = pd.read_json(self._path_dtypes, orient='index').to_dict()[0]
        con = duckdb.connect()
        con.create_function('check_to_num', QueriesSales.check_to_num)

        con.query(QueriesSales.create_empty_istin_prodazhi)
        
        for i in self._lists_dict[self.weekday_mark]:
                print(f'Читается файл {i}')
                region = pd.read_csv(self._path_destination+i,
                                    delimiter='	',  
                                    decimal=',', 
                                    low_memory=False,
                                    converters={'column': lambda x: 0 if (x == 'NA' or x == """''""" or x == '') else x,
                                                'column': lambda x: 0 if (x == 'NA' or x == """''""" or x == '') else x,
                                                'column': lambda x: 0 if (x == 'NA' or x == """''""" or x == '') else x,
                                                'column': lambda x: 0 if (x == 'NA' or x == """''""" or x == '') else x}
                                    ).astype(dtypes)
                if len(region) == 0:
                        continue
                region['column'] = region['column'].replace({pd.NA:0})
                con.query(QueriesSales.create_TrueSales_week)
        
        to_return = con.query(""" SELECT * FROM "истинные продажи сегодня" """).df()
        con.close()

        return to_return
 
    def _download_data(self):
        for i in list(self._lists_dict[self.weekday_mark]):
            if pd.Series(os.listdir(self._path_destination)).isin([i]).any() == False:
                shutil.copyfile(self._path_oboroti+i, self._path_destination+i)
        print('Текст')
    
    def _check_files_month(self, foldername):
        list_to_return = []
        file_names = os.listdir(self._path_oboroti+foldername)
        for i in file_names:
            if os.path.getsize(self._path_oboroti+foldername+i)/1024 > 1:
                list_to_return.append(i)
        self._month_files = list_to_return

    def _download_data_month(self, foldername):
            for i in self._month_files:
                if pd.Series(os.listdir(self._path_destination)).isin([i]).any() == False:
                    shutil.copyfile(self._path_oboroti+foldername+i, self._path_destination+i)
            print('Текст')

    def _sales_month(self) -> pd.DataFrame():

        true_sales = pd.read_csv(self._path_istin_prodazhi, delimiter=';') #Истинные продажи
        nomenklatura = pd.read_csv(self._path_nomenclatura, delimiter=';')
        contragenti = pd.read_csv(self._path_contagenti, delimiter=';').astype({'Код':int})
        rzc = pd.read_csv(self._path_rzc, delimiter=',')
        dtypes = pd.read_json(self._path_dtypes, orient='index').to_dict()[0]
        con = duckdb.connect()
        con.create_function('check_to_num', QueriesSales.check_to_num)
        con.query(QueriesSales.create_empty_istin_prodazhi)

        for i in self._month_files:
                region = pd.read_csv(self._path_destination+i, delimiter='	', decimal=',', low_memory=False).astype(dtypes)
                if len(region) == 0:
                        continue
                region['column'] = region['column'].replace({pd.NA:0})
                con.query(QueriesSales.create_TrueSales_week)

        to_return = con.query(""" SELECT * FROM "таблица" """).df()
        con.close()
        return to_return

    def create_sales_month(self, foldername):
        self._check_files_month(foldername)
        self._download_data_month(foldername)
        self._salesFrame = self._sales_month()

    def create_access(self):
        
        #Без этого падает заливка данных в аццесс
        self._salesFrame = self._salesFrame.replace(np.nan,0)
        self._salesFrame['column'] = self._salesFrame['column'].str.replace('%','').replace('Без НДС',0).astype('float64')
        self._salesFrame = self._salesFrame.astype(self._df_dtypes)

        if self.weekday_mark == True: # Вторник
            #Переименовать файл -> Удалить дни, которые есть в df из Access -> Проверить логику с разными месяцами -> Добавить данные 
            
            files = pd.Series(os.listdir(os.getenv('access_move_path')))
            access_file = files[files.str.split('.').str[-1] == 'accdb']
            
            file_month = self._dict_month_digit.get(list(access_file.str.split(' '))[0][2])
            self._salesFrame = self._salesFrame[pd.to_datetime(self._salesFrame['column'], dayfirst=True).dt.month.isin([file_month])]

            if (pd.to_datetime(self._salesFrame['column'], dayfirst=True).dt.month > file_month).any() == True: # создать файл, залить только где совпадают месяца
                #апенд очищенного файла
                
                connection_url = "access+pyodbc:///?odbc_connect=DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};" + f"DBQ={self._access_actuall_file}"
                engine = create_engine(connection_url)
                self._salesFrame.to_sql('table', con=engine, if_exists='replace', index=False)

                shutil.copyfile(iznachalniy_path, path+prodazhi+tekushiy_god+tekushiy_mesyac+1+data_vchera)
                os.remove(iznachalniy_path)
           
            else: #просто залить там где совпадает месяц
                #апенд чищенного файла
                self._salesFrame = self._salesFrame[pd.to_datetime(self._salesFrame['ДатаЧека'], dayfirst=True).dt.month.isin([file_month])]
                
                connection_url = "access+pyodbc:///?odbc_connect=DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};" + f"DBQ={self._access_rename_path}"
                engine = create_engine(connection_url)
                self._salesFrame.to_sql('table', con=engine, if_exists='replace', index=False)

        else: #Остальные дни
            
            files = pd.Series(os.listdir(os.getenv('access_move_path')))
            access_file = files[files.str.split('.').str[-1] == 'accdb']
            file_month = self._dict_month_digit.get(list(access_file.str.split(' '))[0][2])
            self._salesFrame = self._salesFrame[pd.to_datetime(self._salesFrame['column'], dayfirst=True).dt.month.isin([file_month])]
            
            if pd.to_datetime(self._salesFrame['column'], dayfirst=True).dt.month.isin([file_month]).all() == True:
                shutil.copyfile(self._access_actuall_file(), str(self._create_new_actuall_file()))
                os.remove(self._access_actuall_file())

                #апенд очищенного файла
                connection_url = "access+pyodbc:///?odbc_connect=DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};" + f"DBQ={self._create_new_actuall_file()}"
                engine = create_engine(connection_url)
                self._salesFrame.to_sql('истинные продажи', con=engine, if_exists='append', index=False, dtype={"column": Float, "column": Integer, "column": Integer, "column": Float, 
                                                                                                                "column": Float, "column": Float, "column": Float, "column": Float, "column": Text,
                                                                                                                "column": Integer, "column": Text, "column": Integer, "column": Text, "column": Text, 
                                                                                                                "column": Integer, "column": Text, "column": Integer, "column": Integer, "column": Text, 
                                                                                                                "column": Text, "column": Text, "column": Integer, "column": Integer, 
                                                                                                                "column": Text, "column": Text })
            
            else: 
                #берем пустой файл, называем как надо, удаляем старый.
                shutil.copyfile(self._access_sample_path, self._create_new_actuall_file)
                os.remove(self._access_actuall_file)
                
                #апенд нового пустого файла
                connection_url = "access+pyodbc:///?odbc_connect=DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};" + f"DBQ={self._create_new_actuall_file}"
                engine = create_engine(connection_url)
                self._salesFrame.to_sql('table', con=engine, if_exists='replace', index=False)

    def _create_base():
        shutil.copyfile(self._access_sample_path, self._access_final_path)

    def create_access2(self):
        #Без этого падает заливка данных в аццесс
        self._salesFrame = self._salesFrame.replace(np.nan,0)
        self._salesFrame['column'] = self._salesFrame['column'].str.replace('%', '').replace('Без НДС', 0).astype('float64')
        self._salesFrame = self._salesFrame.astype(self._df_dtypes)
        
        #Создаем новую базу.        
        shutil.copyfile(self._access_sample_path, self._access_final_path)
        
        if self.weekday_mark == True: 
            #Удаление из фрейма предыдущего месяца
            self._salesFrame['column'] = pd.to_datetime(self._salesFrame['ДатаЧека'],dayfirst=True)
            self._salesFrame = self._salesFrame[self._salesFrame['column'].dt.month==int(datetime.date.today().strftime('%m'))]
            
            #Преобразование даты в формат access
            first_new_data_date = pd.to_datetime(self._salesFrame['column'],dayfirst=True).min()
            first_new_data_date2 = ' '.join(f"#{d:%#m/%d/%Y}#" for d in [datetime.datetime(first_new_data_date.year, first_new_data_date.month, first_new_data_date.day)])

            #Выгружаем данные с предыдущей базы
            conn = pyodbc.connect(rf'DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};DBQ={self._access_old_path}')
            cursor = conn.cursor()
            cursor.execute(f"""
                    select [table].* 
                    from [table] 
                    where (([table]."ДатаЧека") < ({first_new_data_date2})); """)
            fetch = cursor.fetchall()
            conn.close()
            
            #Объединяем предыдущую базу и новые данные
            fetch_df = pd.DataFrame(np.reshape(fetch,[len(fetch),25]),columns=np.arange(25))
            fetch_df = fetch_df.rename(columns={0: "column", 1: "column", 2: "Код column", 3: "Сумма со column", 4: "column", 5: "column", 6: "column", 7: "column", 8: "column",
                                                9: "column", 10: "column", 11: "column", 12: "column", 13: "column", 14: "column", 15: "column", 16: "column", 17: "column", 18: "column",
                                                19: "column", 20: "column", 21: "column", 22: "column", 23: "column", 24: "column"})
            merged = pd.concat([self._salesFrame, fetch_df])
            merged.to_csv(os.getenv('path_csv'), index=False)
            
            #Загружаем данные в новую базу
            conn = pyodbc.connect(rf'DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};DBQ={self._access_final_path};ExtendedAnsiSQL=1;')
            conn.autocommit = True
            cursor = conn.cursor()

            # Текстовая спецификация для CSV
            sql = """
                INSERT INTO [table] (columns)
                    SELECT *
                    FROM [Text;Database=path;].sales#csv;
            """
            cursor.execute(sql)
            conn.close()
        
        else:
            #Удаление из фрейма предыдущего месяца
            self._salesFrame['ДатаЧека'] = pd.to_datetime(self._salesFrame['ДатаЧека'],dayfirst=True)
            self._salesFrame = self._salesFrame[self._salesFrame['ДатаЧека'].dt.month==int(datetime.date.today().strftime('%m'))]
            
            #Преобразование даты в формат access
            #self._salesFrame['ДатаЧека'] = pd.to_datetime(self._salesFrame['ДатаЧека'])
            first_new_data_date = self._salesFrame.loc[self._salesFrame['ДатаЧека'].dt.month==int(datetime.date.today().strftime('%m')),'ДатаЧека'].min()
            first_new_data_date2 = ' '.join(f"#{d:%#m/%d/%Y}#" for d in [datetime.datetime(first_new_data_date.year, first_new_data_date.month, first_new_data_date.day)])
            print(first_new_data_date2)
            #Выгружаем данные с предыдущей базы
            conn = pyodbc.connect(rf'DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};DBQ={self._access_old_path}')
            cursor = conn.cursor()
            cursor.execute(f"""
                    select [table].* 
                    from [table] 
                    where (([table]."ДатаЧека") < ({first_new_data_date2}) and (Month([table]."ДатаЧека")={self._date.month})); """)
            fetch = cursor.fetchall()
            conn.close()

                        #Объединяем предыдущую базу и новые данные
            fetch_df = pd.DataFrame(np.reshape(fetch,[len(fetch),25]),columns=np.arange(25))
            fetch_df = fetch_df.rename(columns={0: "column", 1: "column", 2: "column", 3: "column", 4: "column", 5: "column", 6: "column", 7: "column", 8: "column",
                                                9: "column", 10: "column", 11: "column", 12: "column", 13: "column", 14: "column", 15: "column", 16: "column", 17: "column", 18: "column",
                                                19: "column", 20: "column", 21: "column", 22: "column", 23: "column", 24: "column"})
            merged = pd.concat([self._salesFrame, fetch_df])
            merged.to_csv(os.getenv('path_csv'), index=False)
            
            #Загружаем данные в новую базу
            conn = pyodbc.connect(rf'DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};DBQ={self._access_final_path};ExtendedAnsiSQL=1;')
            conn.autocommit = True
            cursor = conn.cursor()

            # Текстовая спецификация для CSV
            sql = """
                INSERT INTO [table] (columns)
                    SELECT *
                    FROM [Text;Database=path;].sales#csv;
            """
            cursor.execute(sql)
            conn.close()

    def create_access_month(self):
        #Без этого падает заливка данных в аццесс
        self._salesFrame = self._salesFrame.replace(np.nan,0)
        self._salesFrame['column'] = self._salesFrame['column'].str.replace('%', '').replace('Без НДС', 0).astype('float64')
        self._salesFrame = self._salesFrame.astype(self._df_dtypes)

        #Создаем новую базу.        
        shutil.copyfile(self._access_sample_path, self._access_month_path)

        #Создаем файл, который будет загружаться в базу
        self._salesFrame.to_csv(os.getenv('path_csv'), index=False)

        #Загружаем данные в новую базу
        conn = pyodbc.connect(rf'DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};DBQ={self._access_month_path};ExtendedAnsiSQL=1;')
        conn.autocommit = True
        cursor = conn.cursor()
        # Текстовая спецификация для CSV
        sql = """
            INSERT INTO [истинные продажи] (columns)
                SELECT *
                FROM [Text;Database=path;].sales#csv;
        """
        cursor.execute(sql)
        conn.close()

    def update_rzc(self):
        rzc = pd.read_csv(self._path_rzc)
        df = pd.read_csv(self._path_update_rzc, header=5, delimiter='	', usecols=[1,2,3,4],decimal=',')
        df = df[df['column'].str.find('column') < 0]
        df = df[pd.DataFrame({1:df['column'] > 0, 2:df['column'].notna()}).all(axis=1)] 
        df = df[df['column'] > 0] 
        df.loc[df['column'].str.find('column') > -1,'column'] = 1
        df.loc[df['column'].str.find('column') > -1,'column'] = 2
        df.loc[df['column'].isna(),'column'] = 3
        df = df.sort_values(by=['column','column'], ascending=True)
        df = df.drop_duplicates(subset='column',keep='first')
        fin = pd.concat([rzc[((rzc['column'].isin(df['column'])-1)*-1).astype(bool)],df[['column','column','column','column']].rename(columns={'column':'column','column':'column','column':'column','column':'column'})])
        fin.to_csv(self._path_rzc, index=False) 
    
    def move_file(self): 
        shutil.copyfile(self._access_final_path, self._access_move_path)