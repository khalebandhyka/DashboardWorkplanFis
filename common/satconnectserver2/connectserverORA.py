"""
Update : 2023-11-02
SatConnectServer Versi 2
Return dictionary
Version : 1.0.0
Requirements :
 Standard Lib : satlog
 Library : cx_Oracle
"""

import cx_Oracle
import os
from .satlog import Logger
cx_Oracle.init_oracle_client(lib_dir=r"E:/instantclient_21_10") 
Log = Logger()

class DatabaseORA():
    def __init__(self, paramDatabase, autocommit = False):
        
        self.__paramDatabase = paramDatabase
        self.status = {"status":False,"msg":"","errorcode":""}
        self.__ConnectDatabase(autocommit)

    def __ConnectDatabase(self, autocommit):
        # try :
        dictParser = DictParserCFG()._main(self.__paramDatabase)
        if dictParser[0] :
            valParser = dictParser[1].get(self.__paramDatabase.upper(),None)
            # try:
            username = valParser.get("username")
            database_name = valParser.get("databaseName")
            password = valParser.get("password")
            host = valParser.get("host", "127.0.0.1")
            port = valParser.get("port")
            # hasil = username+'/'+password+'@'+host+':'+port+'/'+database_name
            dns = host+':'+port+'/'+database_name
            
            # try:
            # max_loop = 10
            # current_loop = 0
            try:
                self._conn = cx_Oracle.connect(username, password, dns)
                self._curs = self._conn.cursor()
                self.status = {"status":True, "msg":"Koneksi Database Oracle Berhasil","errorcode":"00"}
            except cx_Oracle.Error as e:
                Log.error(message=e)
                self.status = {"status":False, "msg":"Koneksi Database Error, Terdapat kesalahan Koneksi","errorcode":"01"}
            except Exception as e:
                Log.error(message=e)
                self.status = {"status":False, "msg":"Error Konfigurasi Database","errorcode":"02"}

            # while current_loop < max_loop:
            #     try:
                    # self._conn = cx_Oracle.Connection(hasil)
            #         Log.error('---'+self._conn)
            #         current_loop = 10
            #     except:
            #         current_loop += 1
            # self._conn.autocommit = autocommit
            # self._curs = self._conn.cursor()
            # self.status = {"status":True, "msg":"Koneksi Database Postgres Berhasil","errorcode":"00"}
                # except cx_Oracle.Error as e:
                #     Log.error(message=e)
                #     self.status = {"status": False, "msg": "Koneksi Database Error, Terdapat kesalahan Koneksi","errorcode":"01"}
            # except Exception as e:
            #     Log.error(message=e)
            #     self.status = {"status": False, "msg": "Error Konfigurasi Database","errorcode":"02"}
        else :
            Log.error("File Not Found")
            self.status = {"status": False, "msg": "File Not Found","errorcode":"03"}
        # except Exception as e:
        #     Log.error(message=e)
        #     self.status = {"status": False, "msg": "Error database init konfigurasi","errorcode":"04"}

    def select (self, select_string):   
        '''
            Fungsi ini digunakan untuk select query yang tidak membutuhkan parameter
            @param select_string: Merupakan statement query yang dipakai
            @return: status = nilai boolean (True = berhasil, False = gagal)
                    result = hasil nilai data yang didapatkan 
        '''    
        result = {"status":False,"data":"","msg":"","rowcount":"","errorcode":"","errormsg":""}
        if self.status["status"] :
            try:
                self._curs.execute(select_string)
                result["data"] = self._curs.fetchall()
                result["rowcount"] = self._curs.rowcount
                result["status"] = True
                result["msg"] = "select statement berhasil"
                result["errorcode"] = "0"
            except Exception as e :
                self._curs.execute("rollback")
                nilai = "Log Error ORACode : %s - query: %s " % (str(e), select_string)
                msgerror = str(e)
                Log.error(message=nilai)
                result["errorcode"] = str(e)
                result["msg"] = msgerror
                result["errormsg"] = msgerror.split("\n")[0]
            return result
        else :
            return self.status

    def selectData (self, select_string, param,rownum):
        '''
            Fungsi ini digunakan untuk select query yang membutuhkan parameter
            @param select_string: Merupakan statement query yang dipakai
            @param param: Merupakan inputan parameter yang dibutuhkan
            @return: status =  nilai boolean (True = berhasil, False = gagal)
                    result =hasil nilai data yang didapatkan 
        ''' 
        result = {"status":False,"data":"","msg":"","rowcount":"","errorcode":"","errormsg":""}
        if self.status["status"]:
            try:
                self._curs.execute(select_string, param)
                if rownum == "ALL":
                    data = self._curs.fetchall()
                else:
                    data = self._curs.fetchmany(int(rownum))
                result["data"] = data
                result["rowcount"] = self._curs.rowcount
                result["status"] = True
                result["msg"] = "select statement berhasil"
                result["errorcode"] = "0"
            except Exception as e :
                self._curs.execute("rollback")
                nilai = "Log Error ORACode : %s - query: %s " % (str(e), select_string)
                msgerror = str(e)
                Log.error(message=nilai)
                result["errorcode"] = str(e)
                result["msg"] = msgerror
                result["errormsg"] = msgerror.split("\n")[0]
            return result
        else :
            return self.status

    def selectHeader (self, select_string):
        '''
            Fungsi ini digunakan untuk select query yang tidak membutuhkan parameter dan membutuhkan header
            @param select_string: Merupakan statement query yang dipakai
            @return: status =  nilai boolean apabila gagal / sebagai nilai list header apabila berhasil
                    result = hasil nilai data yang didapatkan 
        '''      
        result = {"status":False,"data":"","msg":"","rowcount":"","errorcode":"","errormsg":""}
        data = []
        if self.status["status"]:
            try:
                self._curs.execute(select_string)
                header = []
                for col in self._curs.description:
                    header.append(col[0])
                dataTemp = self._curs.fetchall()
                data.append(header)
                data.append(dataTemp)
                result["data"] = data
                result["rowcount"] = self._curs.rowcount
                result["status"] = True
                result["msg"] = "select statement berhasil"
                result["errorcode"] = "0"
            except Exception as e :
                self._curs.execute("rollback")
                nilai = "Log Error ORACode : %s - query: %s " % (str(e), select_string)
                msgerror = str(e)
                Log.error(message=nilai)
                result["errorcode"] = str(e)
                result["msg"] = msgerror
                result["errormsg"] = msgerror.split("\n")[0]
            return result
        else :
            return self.status

    def selectDataHeader (self, select_string, param): 
        '''
            Fungsi ini digunakan untuk select query yang membutuhkan parameter dan membutuhkan header
            @param select_string: Merupakan statement query yang dipakai
            @param param: Merupakan inputan parameter yang dibutuhkan
            @return: status =  nilai boolean apabila gagal / sebagai nilai list header apabila berhasil
                    result = hasil nilai data yang didapatkan 
        '''      
        result = {"status":False,"data":"","msg":"","rowcount":"","errorcode":"","errormsg":""}
        data = []
        if self.status["status"]:
            try:
                self._curs.execute(select_string, param)
                header = []
                for col in self._curs.description:
                    header.append(col[0])
                dataTemp = self._curs.fetchall()
                data.append(header)
                data.append(dataTemp)
                result["data"] = data
                result["rowcount"] = self._curs.rowcount
                result["status"] = True
                result["msg"] = "select statement berhasil"
                result["errorcode"] = "0"
            except Exception as e :
                self._curs.execute("rollback")
                nilai = "Log Error ORACode : %s - query: %s " % (str(e), select_string)
                msgerror = str(e)
                Log.error(message=nilai)
                result["errorcode"] = str(e)
                result["msg"] = msgerror
                result["errormsg"] = msgerror.split("\n")[0]
            return result
        else :
            return self.status

    def execute (self, exec_string):
        '''
            Fungsi ini digunakan untuk memproses query (insert) yang tidak membutuhkan parameter dan membutuhkan commit
            @param exec_string: Merupakan statement query yang dipakai
            @return: status =  nilai boolean (True = berhasil, False = gagal)
                    result = hasil nilai data yang didapatkan 
        '''   
        result = {"status":False,"data":"","msg":"","rowcount":"","errorcode":"","errormsg":""}
        if self.status["status"]:
            try:
                self._curs.execute(exec_string)
                self._curs.execute("commit")
                result["rowcount"] = self._curs.rowcount
                result["status"] = True
                result["msg"] = "execute statement berhasil"
                result["errorcode"] = "0"
            except Exception as e :
                self._curs.execute("rollback")
                nilai = "Log Error ORACode : %s - query: %s " % (str(e), exec_string)
                msgerror = str(e)
                Log.error(message=nilai)
                result["errorcode"] = str(e)
                result["msg"] = msgerror
                result["errormsg"] = msgerror.split("\n")[0]
            return result
        else :
            return self.status

    def executeData (self, exec_string, param):
        '''
            Fungsi ini digunakan untuk memproses query (insert) yang membutuhkan parameter dan commit
            @param exec_string: Merupakan statement query yang dipakai            
            @param param: Merupakan inputan parameter yang dibutuhkan
            @return: status =  nilai boolean (True = berhasil, False = gagal)
                    result = hasil nilai data yang didapatkan 
        '''   
        result = {"status":False,"data":"","msg":"","rowcount":"","errorcode":"","errormsg":""}
        if self.status["status"]:
            try:
                self._curs.execute(exec_string, param)
                self._curs.execute("commit")
                result["rowcount"] = self._curs.rowcount
                result["status"] = True
                result["msg"] = "execute statement berhasil"
                result["errorcode"] = "0"
            except Exception as e :
                self._curs.execute("rollback")
                nilai = "Log Error ORACode : %s - query: %s " % (str(e), exec_string)
                msgerror = str(e)
                Log.error(message=nilai)
                result["errorcode"] = str(e)
                result["msg"] = msgerror
                result["errormsg"] = msgerror.split("\n")[0]
            return result
        else :
            return self.status

    def executePro(self, exec_string, param):
        '''
            @param exec_string: Merupakan statement query yang dipakai            
            @param param: Merupakan inputan parameter yang dibutuhkan
            @return: status =  nilai boolean (True = berhasil, False = gagal)
                    result = hasil nilai data yang didapatkan 
        '''   
        result = {"status":False,"data":"","msg":"","rowcount":"","errorcode":"","errormsg":""}
        if self.status["status"]:
            try:
                self._curs.callproc(exec_string, param)
                result["rowcount"] = self._curs.rowcount
                result["status"] = True
                result["msg"] = "executePro statement berhasil"
                result["errorcode"] = "0"
            except Exception as e :
                self._curs.execute("rollback")
                nilai = "Log Error ORACode : %s - query: %s " % (str(e), exec_string)
                msgerror = str(e)
                Log.error(message=nilai)
                result["errorcode"] = str(e)
                result["msg"] = msgerror
                result["errormsg"] = msgerror.split("\n")[0]
            return result
        else :
            return self.status 

    def executeMany(self, exec_string, param):
        """
            Fungsi ini digunakan untuk memproses query (insert) yang membutuhkan parameter dan commit
            @param exec_string: Merupakan statement query yang dipakai
            @param param: Merupakan inputan parameter yang dibutuhkan
            @return: status = nilai boolean (True = berhasil, False = gagal)
                    data = Hasil select statement
                    msg = message informasi
                    notice = return message dari procedure database
                    rowcount = jumlah baris
                    errorcode = code error dari postgres
                    errormsg = msg error yang dapat ditampilkan ke user/client
            @rtype: dict
        """
        result = {"status":False,"data":"","msg":"","rowcount":"","errorcode":"","errormsg":""}
        if self.status["status"]:
            try:
                self._curs.executemany(exec_string, param)
                self._curs.execute("commit")
                result["rowcount"] = self._curs.rowcount
                result["status"] = True
                result["msg"] = "executemany statement berhasil"
                result["errorcode"] = "0"
            except Exception as e :
                self._curs.execute("rollback")
                nilai = "Log Error ORACode : %s - query: %s " % (str(e), exec_string)
                msgerror = str(e)
                Log.error(message=nilai)
                result["errorcode"] = str(e)
                result["msg"] = msgerror
                result["errormsg"] = msgerror.split("\n")[0]
            return result
        else :
            return self.status

    def close(self):
        '''
            Fungsi ini digunakan menutup koneksi
            @return: status =  nilai boolean (True = berhasil, False = gagal)
                    result = hasil nilai data yang didapatkan 
        '''  
        result = {"status":False,"data":"","msg":"","rowcount":"","errorcode":"","errormsg":""}
        if self.status["status"]:
            try:
                self._conn.close()
                result["status"] = True
                result["msg"] = "Berhasil Menutup Koneksi"
                result["errorcode"] = "0"
            except Exception as e :
                nilai = "Log Error PGCode : %s - query: %s " % (str(e), "Delete Connection")
                msgerror = str(e)
                Log.error(message=nilai)
                result["errorcode"] = str(e)
                result["msg"] = msgerror
                result["errormsg"] = msgerror.split("\n")[0]
            return result    

    def executeFunc(self, exec_string, paramString):
        '''
            Fungsi ini digunakan untuk memproses query (insert) yang membutuhkan parameter dan commit
            @param exec_string: Merupakan statement query yang dipakai            
            @param paramString: Merupakan inputan parameter yang dibutuhkan
            @return: status =  nilai boolean (True = berhasil, False = gagal)
                    result = hasil nilai data yang didapatkan 
        '''   
        result = {"status":False,"data":"","msg":"","rowcount":"","errorcode":"","errormsg":""}
        if self.status["status"]:
            try:
                myVar = self._curs.var(cx_Oracle.STRING)
                vResult = self._curs.callfunc(exec_string, myVar, paramString)
                result["data"] = vResult
                result["rowcount"] = self._curs.rowcount
                result["status"] = True
                result["msg"] = "executeFunc statement berhasil"
                result["errorcode"] = "0"
            except Exception as e :
                self._curs.execute("rollback")
                nilai = "Log Error ORACode : %s - query: %s " % (str(e), exec_string)
                msgerror = str(e)
                Log.error(message=nilai)
                result["errorcode"] = str(e)
                result["msg"] = msgerror
                result["errormsg"] = msgerror.split("\n")[0]
            return result
        else :
            return self.status

    def  executeDataNoCommit (self, exec_string, param):
        '''
            Fungsi ini digunakan untuk memproses query yang membutuhkan parameter dan tidak membutuhkan commit
            @param exec_string: Merupakan statement query yang dipakai            
            @param param: Merupakan inputan parameter yang dibutuhkan
            @return: status =  nilai boolean (True = berhasil, False = gagal)
                    result = hasil nilai data yang didapatkan 
        '''   
        result = {"status":False,"data":"","msg":"","rowcount":"","errorcode":"","errormsg":""}
        if self.status["status"]:
            try:
                self._curs.execute(exec_string, param)
                result["rowcount"] = self._curs.rowcount
                result["status"] = True
                result["msg"] = "execute statement berhasil"
                result["errorcode"] = "0"
            except Exception as e :
                self._curs.execute("rollback")
                nilai = "Log Error ORACode : %s - query: %s " % (str(e), exec_string)
                msgerror = str(e)
                Log.error(message=nilai)
                result["errorcode"] = str(e)
                result["msg"] = msgerror
                result["errormsg"] = msgerror.split("\n")[0]
            return result
        else :
            return self.status

    def forCommit (self):
        '''
            Fungsi ini digunakan commit query
            @return: status =  nilai boolean (True = berhasil, False = gagal)
                    result = hasil nilai data yang didapatkan 
        '''   
        status=True
        data=""
        try:
            self._conn.commit()
        except cx_Oracle.Error as exc:
            error, = exc
            status=False
            data = "Error : "+ str(self.__paramDatabase)+" - " +str(error)
            data2 = "EXECUTE ERROR :  FORCOMMIT!! "

            nilai= "Log "+str(data)+"-"+str(data2)
            Log.error(message=nilai)


        result = data
        return status,result
   
    def __delete__(self):
        self.delete()

class DictParserCFG() :
    def __init__(self):
        self.__dict = {}

    def _main(self,param):
        try :
            with open(f"{os.getcwd()}/common/config/Connection2.cfg", "r") as stream:
                line = stream.read()
            listLine = line.split("\n")
            
            for val in listLine :
                valDB = decoder(val.split(" "))
                if valDB[0].upper() == param.upper():
                    dictValDB = self.__split(valDB)
                    self.__dict[valDB.pop(0).upper()] = dictValDB
                    return True,self.__dict
            return False, self.__dict
        except :
            return False,self.__dict

    def __split(self,param):
        databaseAlias, databaseName, host, username, password, port, schema = param
        if os.environ.get("GAE_ENV") == "standard" or os.environ.get("CLOUD_APPS") == "CLOUD_RUN" :
            if ":" in host :
                host = "/cloudsql/{instance}".format(instance=host)
        return {
            "databaseName": databaseName.lower(),
            "host": host,
            "username": username.lower(),
            "password": password,
            "port": port,
            "schema": schema.lower()
        }

def decoder(data):
    """
    Fungsi ini untuk decode ordinal menjadi char
    @param data: list of encoded string
    @type data: list[str]
    @return: decoded list of string
    @rtype: list[str]
    """
    result = []
    for datum in data:
        temp = ""
        for x in datum.strip().split("+"):
            temp = temp + chr(int(x))
        result.append(temp)
    return result