// Import the functions you need from the SDKs you need
import { initializeApp } from "firebase/app";
import { getAnalytics } from "firebase/analytics";
// TODO: Add SDKs for Firebase products that you want to use
// https://firebase.google.com/docs/web/setup#available-libraries

// Your web app's Firebase configuration
// For Firebase JS SDK v7.20.0 and later, measurementId is optional
const firebaseConfig = {
  apiKey: "AIzaSyCJfK55SILG8X0QHFzFoBMh1Eyu4lq-oHM",
  authDomain: "test1-3a1ac.firebaseapp.com",
  databaseURL: "https://test1-3a1ac-default-rtdb.firebaseio.com",
  projectId: "test1-3a1ac",
  storageBucket: "test1-3a1ac.appspot.com",
  messagingSenderId: "1079616842106",
  appId: "1:1079616842106:web:691b33a5a4bb1ac3dacec3",
  measurementId: "G-39HFM41EB3"
};

// Initialize Firebase
const app = initializeApp(firebaseConfig);
const analytics = getAnalytics(app);